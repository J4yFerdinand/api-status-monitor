import { createServer } from 'node:http';
import type { AddressInfo } from 'node:net';

import { test, expect } from '@playwright/test';

test.describe('E2E - Dashboard', () => {
  test('should display the empty state when no endpoints exist', async ({
    page,
  }) => {
    await page.goto('/');

    await expect(
      page.getByRole('heading', {
        name: '📭 No endpoints found',
      }),
    ).toBeVisible();

    await expect(
      page.getByText(
        'Add an endpoint to start monitoring its status.',
      ),
    ).toBeVisible();
  });

  test('should display an operational endpoint', async ({
    page,
    request,
  }) => {
    const server = createServer((_req, res) => {
      res.writeHead(200, {
        'Content-Type': 'text/plain',
      });

      res.end('OK');
    });

    await new Promise<void>((resolve, reject) => {
      server.once('error', reject);
      server.listen(0, '127.0.0.1', resolve);
    });

    let endpoint: { id: number } | undefined;

    try {
      const address = server.address() as AddressInfo;

      const response = await request.post(
        'http://localhost:8000/endpoints',
        {
          data: {
            name: 'E2E - Operational Endpoint',
            url: `http://127.0.0.1:${address.port}`,
            method: 'GET',
          },
        },
      );

      expect(response.status()).toBe(201);

      endpoint = await response.json();
      await page.goto('/');

      const endpointItem = page
        .getByRole('listitem')
        .filter({ hasText: 'E2E - Operational Endpoint' });

      await expect(
        endpointItem.getByText('🟢 Operational'),
      ).toBeVisible();
    } finally {
      if (endpoint?.id) {
        await request.delete(
          `http://localhost:8000/endpoints/${endpoint.id}`,
        );
      }

      await new Promise<void>((resolve, reject) => {
        server.close((error) => {
          if (error) {
            reject(error);
          } else {
            resolve();
          }
        });
      });
    }
  });

  test('should display a down endpoint', async ({
    page,
    request,
  }) => {
    const server = createServer((_req, res) => {
      res.writeHead(503, {
        'Content-Type': 'text/plain',
      });

      res.end('Service Unavailable');
    });

    await new Promise<void>((resolve, reject) => {
      server.once('error', reject);
      server.listen(0, '127.0.0.1', resolve);
    });

    let endpoint: { id: number } | undefined;

    try {
      const address = server.address() as AddressInfo;

      const response = await request.post(
        'http://localhost:8000/endpoints',
        {
          data: {
            name: 'E2E - Down Endpoint',
            url: `http://127.0.0.1:${address.port}`,
            method: 'GET',
          },
        },
      );

      expect(response.status()).toBe(201);

      endpoint = await response.json();

      await page.goto('/');

      const endpointItem = page
        .getByRole('listitem')
        .filter({ hasText: 'E2E - Down Endpoint' });

      await expect(
        endpointItem.getByText('🔴 Down'),
      ).toBeVisible();

      await expect(
        endpointItem.getByText('🟢 Operational'),
      ).not.toBeVisible();
    } finally {
      if (endpoint?.id) {
        await request.delete(
          `http://localhost:8000/endpoints/${endpoint.id}`
        );
      };

      await new Promise<void>((resolve, reject) => {
        server.close((error) => {
          if (error) {
            reject(error)
          } else {
            resolve();
          }
        });
      });
    }
  });

  test('should display a down endpoint when server responds with HTTP 404', async ({
    page,
    request,
  }) => {
    const server = createServer((_req, res) => {
      res.writeHead(404, {
        'Content-Type': 'text/plain',
      });

      res.end('Not Found');
    });

    await new Promise<void>((resolve, reject) => {
      server.once('error', reject);
      server.listen(0, '127.0.0.1', resolve);
    });

    let endpoint: { id: number } | undefined;

    try {
      const address = server.address() as AddressInfo;

      const response = await request.post(
        'http://localhost:8000/endpoints',
        {
          data: {
            name: 'E2E - HTTP 404 Endpoint',
            url: `http://127.0.0.1:${address.port}`,
            method: 'GET',
          },
        },
      );

      expect(response.status()).toBe(201);

      endpoint = await response.json();

      await page.goto('/');

      const endpointItem = page
        .getByRole('listitem')
        .filter({ hasText: 'E2E - HTTP 404 Endpoint' });

      await expect(
        endpointItem.getByText('🔴 Down'),
      ).toBeVisible();
    } finally {
      if (endpoint?.id) {
        await request.delete(
          `http://localhost:8000/endpoints/${endpoint.id}`,
        );
      }

      await new Promise<void>((resolve, reject) => {
        server.close((error) => {
          if (error) {
            reject(error);
          } else {
            resolve();
          }
        });
      });
    }
  });

  test('should display a down endpoint when server responds with HTTP 500', async ({
    page,
    request,
  }) => {
    const server = createServer((_req, res) => {
      res.writeHead(500, {
        'Content-Type': 'text/plain',
      });

      res.end('Internal Server Error');
    });

    await new Promise<void>((resolve, reject) => {
      server.once('error', reject);
      server.listen(0, '127.0.0.1', resolve);
    });

    let endpoint: { id: number } | undefined;

    try {
      const address = server.address() as AddressInfo;

      const response = await request.post(
        'http://localhost:8000/endpoints',
        {
          data: {
            name: 'E2E - HTTP 500 Endpoint',
            url: `http://127.0.0.1:${address.port}`,
            method: 'GET',
          },
        },
      );

      expect(response.status()).toBe(201);

      endpoint = await response.json();

      await page.goto('/');

      const endpointItem = page
        .getByRole('listitem')
        .filter({ hasText: 'E2E - HTTP 500 Endpoint' });

      await expect(
        endpointItem.getByText('🔴 Down'),
      ).toBeVisible();
    } finally {
      if (endpoint?.id) {
        await request.delete(
          `http://localhost:8000/endpoints/${endpoint.id}`,
        );
      }

      await new Promise<void>((resolve, reject) => {
        server.close((error) => {
          if (error) {
            reject(error);
          } else {
            resolve();
          }
        });
      });
    }
  });

  test('should display multiple endpoints with different statuses', async ({
    page,
    request,
  }) => {
    const endpoints = [
      {
        name: 'E2E - Multiple A',
        statusCode: 200,
        expectedStatus: '🟢 Operational',
        delay: 0,
      },
      {
        name: 'E2E - Multiple B',
        statusCode: 503,
        expectedStatus: '🔴 Down',
        delay: 0,
      },
      {
        name: 'E2E - Multiple C',
        statusCode: 200,
        expectedStatus: '🟢 Operational',
        delay: 0,
      },
      {
        name: 'E2E - Multiple D',
        statusCode: 200,
        expectedStatus: '🟡 Slow',
        delay: 1500,
      },
    ];

    const servers = endpoints.map(({ statusCode, delay }) =>
      createServer((_req, res) => {
        setTimeout(() => {
          res.writeHead(statusCode, {
            'Content-Type': 'text/plain',
          });

          res.end('E2E Response');
        }, delay);
      }),
    );

    const endpointIds: number[] = [];

    try {
      for (const server of servers) {
        await new Promise<void>((resolve, reject) => {
          server.once('error', reject);
          server.listen(0, '127.0.0.1', resolve);
        });
      }

      for (let i = 0; i < endpoints.length; i++) {
        const address = servers[i].address() as AddressInfo;

        const response = await request.post(
          'http://localhost:8000/endpoints',
          {
            data: {
              name: endpoints[i].name,
              url: `http://127.0.0.1:${address.port}`,
              method: 'GET',
            },
          },
        );

        expect(response.status()).toBe(201);

        const endpoint: { id: number } = await response.json();

        endpointIds.push(endpoint.id);
      }

      await page.goto('/');

      for (const endpoint of endpoints) {
        const endpointItem = page
          .getByRole('listitem')
          .filter({ hasText: endpoint.name });

        await expect(endpointItem).toBeVisible();

        await expect(
          endpointItem.getByText(endpoint.expectedStatus),
        ).toBeVisible();
      }
    } finally {
      for (const endpointId of endpointIds) {
        await request.delete(
          `http://localhost:8000/endpoints/${endpointId}`,
        );
      }

      for (const server of servers) {
        await new Promise<void>((resolve, reject) => {
          server.close((error) => {
            if (error) {
              reject(error);
            } else {
              resolve();
            }
          });
        });
      }
    }
  });

  test('should display an empty state when no valid historical measurements exist', async ({
    page,
    request,
  }) => {
    const server = createServer((_req, res) => {
      res.writeHead(302, {
        Location: '/redirected',
      });

      res.end();
    });

    await new Promise<void>((resolve, reject) => {
      server.once('error', reject);
      server.listen(0, '127.0.0.1', resolve);
    });

    let endpoint: { id: number } | undefined;

    try {
      const address = server.address() as AddressInfo;

      const response = await request.post(
        'http://localhost:8000/endpoints',
        {
          data: {
            name: 'E2E - Empty History Endpoint',
            url: `http://127.0.0.1:${address.port}`,
            method: 'GET',
          },
        },
      );

      expect(response.status()).toBe(201);

      endpoint = await response.json();

      await page.goto('/');

      const endpointItem = page
        .getByRole('listitem')
        .filter({ hasText: 'E2E - Empty History Endpoint' });

      await expect(endpointItem).toBeVisible();

      await endpointItem
        .getByRole('button', { name: '📊 View statistics' })
        .click();

      await expect(
        endpointItem.getByText(
          '📭 No valid response-time measurements are available yet.',
        ),
      ).toBeVisible();
    } finally {
      if (endpoint?.id) {
        await request.delete(
          `http://localhost:8000/endpoints/${endpoint.id}`,
        );
      }

      if (server.listening) {
        await new Promise<void>((resolve, reject) => {
          server.close((error) => {
            if (error) {
              reject(error);
            } else {
              resolve();
            }
          });
        });
      }
    }
  });

  test('should display a down endpoint when request times out', async ({
    page,
    request,
  }) => {
    const server = createServer((_req, res) => {
      setTimeout(() => {
        res.writeHead(200, {
          'Content-Type': 'text/plain',
        });

        res.end('Delayed Response');
      }, 6000);
    });

    await new Promise<void>((resolve, reject) => {
      server.once('error', reject);
      server.listen(0, '127.0.0.1', resolve);
    });

    let endpoint: { id: number } | undefined;

    try {
      const address = server.address() as AddressInfo;

      const response = await request.post(
        'http://localhost:8000/endpoints',
        {
          data: {
            name: 'E2E - Timeout Endpoint',
            url: `http://127.0.0.1:${address.port}`,
            method: 'GET',
          },
        },
      );

      expect(response.status()).toBe(201);

      endpoint = await response.json();

      await page.goto('/');

      const endpointItem = page
        .getByRole('listitem')
        .filter({ hasText: 'E2E - Timeout Endpoint' });

      await expect(endpointItem).toBeVisible({
        timeout: 10_000,
      });

      await expect(
        endpointItem.getByText('🔴 Down'),
      ).toBeVisible({
        timeout: 10_000,
      });
    } finally {
      if (endpoint?.id) {
        await request.delete(
          `http://localhost:8000/endpoints/${endpoint.id}`,
        );
      }

      if (server.listening) {
        await new Promise<void>((resolve, reject) => {
          server.close((error) => {
            if (error) {
              reject(error);
            } else {
              resolve();
            }
          });
        });
      }
    }
  });

  test('should display a down endpoint when connection fails', async ({
    page,
    request,
  }) => {
    const server = createServer();

    await new Promise<void>((resolve, reject) => {
      server.once('error', reject);
      server.listen(0, '127.0.0.1', resolve);
    });

    let endpoint: { id: number } | undefined;

    try {
      const address = server.address() as AddressInfo;

      const response = await request.post(
        'http://localhost:8000/endpoints',
        {
          data: {
            name: 'E2E - Connection Error Endpoint',
            url: `http://127.0.0.1:${address.port}`,
            method: 'GET',
          },
        },
      );

      expect(response.status()).toBe(201);

      endpoint = await response.json();

      //* Close the server before the dashboard checks the endpoint.
      await new Promise<void>((resolve, reject) => {
        server.close((error) => {
          if (error) {
            reject(error);
          } else {
            resolve();
          }
        });
      });

      await page.goto('/');

      const endpointItem = page
        .getByRole('listitem')
        .filter({ hasText: 'E2E - Connection Error Endpoint' });

      await expect(
        endpointItem.getByText('🔴 Down'),
      ).toBeVisible();
    } finally {
      if (endpoint?.id) {
        await request.delete(
          `http://localhost:8000/endpoints/${endpoint.id}`,
        );
      }

      if (server.listening) {
        await new Promise<void>((resolve, reject) => {
          server.close((error) => {
            if (error) {
              reject(error);
            } else {
              resolve();
            }
          });
        });
      }
    }
  });
});
