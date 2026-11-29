// k6 load test of the Swagger Petstore API.
//
//   k6 run k6/load-test.js                         -> "load" profile against http://localhost:8080/v2
//   k6 run -e PROFILE=smoke k6/load-test.js        -> 1 user, quick sanity check
//   k6 run -e PROFILE=stress k6/load-test.js       -> pushes beyond normal load
//
// Load tests run against the LOCAL Petstore (Docker) only: putting load on a public service
// you do not own is not acceptable. Set ALLOW_PUBLIC_LOAD=true only for a 1-user smoke check.

import http from 'k6/http';
import { check, group, sleep } from 'k6';
import { Trend, Counter } from 'k6/metrics';

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8080/v2';
const PROFILE = __ENV.PROFILE || 'load';

if (BASE_URL.includes('petstore.swagger.io') && (PROFILE !== 'smoke' || __ENV.ALLOW_PUBLIC_LOAD !== 'true')) {
  throw new Error('Refusing to load-test the public Petstore. Use the local Docker Petstore (see README).');
}

const PROFILES = {
  // Each profile starts with a short ramp-up, then HOLDS its load: a ramp from 0 to 1 user over the whole
  // duration would start the only virtual user at the very end and send no request at all.
  smoke: [
    { duration: '2s', target: 1 },
    { duration: '20s', target: 1 },
  ],
  load: [
    { duration: '20s', target: 10 }, // ramp-up
    { duration: '40s', target: 30 }, // steady load
    { duration: '20s', target: 0 }, // ramp-down
  ],
  stress: [
    { duration: '30s', target: 30 },
    { duration: '60s', target: 100 },
    { duration: '30s', target: 0 },
  ],
};

// Custom business metrics, visible in the summary and the HTML dashboard.
const petLifecycleDuration = new Trend('pet_lifecycle_duration', true);
const petsCreated = new Counter('pets_created');

export const options = {
  scenarios: {
    petstore_users: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: PROFILES[PROFILE],
      gracefulRampDown: '10s',
    },
  },
  // Pass/fail criteria (SLOs): if one threshold is crossed, k6 exits with an error and the CI job fails.
  thresholds: {
    http_req_failed: ['rate<0.01'], // less than 1 % of errors
    http_req_duration: ['p(95)<500', 'p(99)<1000'], // 95 % of requests under 500 ms
    'http_req_duration{name:create pet}': ['p(95)<800'],
    checks: ['rate>0.99'],
    pet_lifecycle_duration: ['p(95)<2000'],
    // Guard: a run that sends no request has 0 % errors and would pass every other threshold.
    pets_created: ['count>0'],
  },
};

const JSON_HEADERS = { headers: { 'Content-Type': 'application/json', Accept: 'application/json' } };

export default function () {
  group('Browse available pets', () => {
    const res = http.get(`${BASE_URL}/pet/findByStatus?status=available`, { tags: { name: 'find by status' } });
    check(res, {
      'find by status: 200': (r) => r.status === 200,
      'find by status: returns a list': (r) => Array.isArray(r.json()),
    });
  });

  group('Pet lifecycle: create, read, delete', () => {
    const started = Date.now();
    const petId = Date.now() * 1000 + __VU * 10 + (__ITER % 10);
    const pet = {
      id: petId,
      name: `k6-pet-${__VU}-${__ITER}`,
      photoUrls: ['https://example.com/pet.png'],
      status: 'available',
    };

    const created = http.post(`${BASE_URL}/pet`, JSON.stringify(pet), { ...JSON_HEADERS, tags: { name: 'create pet' } });
    const ok = check(created, {
      'create pet: 200': (r) => r.status === 200,
      'create pet: same id returned': (r) => r.json('id') === petId,
    });
    if (!ok) return;
    petsCreated.add(1);

    const read = http.get(`${BASE_URL}/pet/${petId}`, { tags: { name: 'get pet' } });
    check(read, { 'get pet: 200': (r) => r.status === 200 });

    const deleted = http.del(`${BASE_URL}/pet/${petId}`, null, { tags: { name: 'delete pet' } });
    check(deleted, { 'delete pet: 200': (r) => r.status === 200 });

    petLifecycleDuration.add(Date.now() - started);
  });

  // Think time: a real user does not fire requests without pause.
  sleep(Math.random() * 1 + 0.5);
}
