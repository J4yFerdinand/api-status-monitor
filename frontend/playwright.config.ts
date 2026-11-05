import process from 'node:process';
import path from 'node:path';
import { defineConfig, devices } from '@playwright/test';


const backendPath = path.resolve(process.cwd(), '../backend');

const pythonPath = path.join(
  backendPath,
  '.venv',
  'Scripts',
  'python.exe',
);

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  retries: 0,
  reporter: 'list',

  use: {
    baseURL: 'http://localhost:5173',
    trace: 'retain-on-failure',
  },

  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],

  webServer: [
    {
      //* Backend: FastAPI
      command: `"${pythonPath}" scripts/reset_e2e_database.py && "${pythonPath}" -m uvicorn app.main:app --host localhost --port 8000`,
      cwd: backendPath,
      url: 'http://localhost:8000/health',
      env: {
        API_STATUS_MONITOR_DB_PATH: 'data/e2e-test.db',
        API_STATUS_MONITOR_DISABLE_MONITOR: 'true',
      },
      reuseExistingServer: !process.env.CI,
      timeout: 30_000,
    },
    {
      //* Frontend: Vite
      command: 'npm run dev -- --host localhost',
      env: {
        VITE_API_URL: 'http://localhost:8000',
      },
      reuseExistingServer: !process.env.CI,
      timeout: 30_000,
    },
  ],
});
