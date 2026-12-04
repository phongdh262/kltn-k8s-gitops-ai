import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

const errorRate = new Rate('kltn_http_error_rate');
const latencyTrend = new Trend('kltn_response_time_ms', true);

const TARGET_VUS = Number(__ENV.VUS || 15);
const STEADY_DURATION = __ENV.STEADY_DURATION || '3m';
const TARGET_URL = __ENV.TARGET_URL || 'https://app.phongdinh.info.vn/';

export const options = {
  scenarios: {
    steady_resilience_load: {
      executor: 'ramping-vus',
      startVUs: 2,
      stages: [
        { duration: '20s', target: TARGET_VUS },
        { duration: STEADY_DURATION, target: TARGET_VUS },
        { duration: '20s', target: 0 },
      ],
      gracefulRampDown: '5s',
    },
  },
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<300'],
    kltn_http_error_rate: ['rate<0.01'],
  },
};

const POD_PATTERN = /Server name:\s*(?:<code>)?web-app/;

export default function () {
  const res = http.get(TARGET_URL, {
    timeout: '5s',
    tags: { scenario: 'resilience', service: 'kltn-web-app' },
  });

  const ok = check(res, {
    'HTTP status 200': (r) => r.status === 200,
    'Served by web-app pod': (r) => Boolean(r.body && POD_PATTERN.test(r.body)),
    'PostgreSQL CONNECTED': (r) => Boolean(r.body && r.body.includes('CONNECTED')),
  });

  errorRate.add(!ok);
  latencyTrend.add(res.timings.duration);
  sleep(0.25);
}
