// Cypress settings for the end-to-end tests (Gherkin scenarios run by Cucumber).
// The app must already be running on http://127.0.0.1:5000.

const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");
const { defineConfig } = require("cypress");
const createBundler = require("@bahmutov/cypress-esbuild-preprocessor");
const { addCucumberPreprocessorPlugin } = require("@badeball/cypress-cucumber-preprocessor");
const { createEsbuildPlugin } = require("@badeball/cypress-cucumber-preprocessor/esbuild");

// Read KEY=VALUE lines from .env (used for SEED_PASSWORD)
function readDotEnv(projectRoot) {
  const file = path.join(projectRoot, ".env");
  if (!fs.existsSync(file)) {
    return {};
  }
  const values = {};
  for (const line of fs.readFileSync(file, "utf8").split(/\r?\n/)) {
    const match = line.match(/^\s*([A-Z_]+)\s*=\s*(.*?)\s*$/);
    if (match) {
      values[match[1]] = match[2].replace(/^["']|["']$/g, "");
    }
  }
  return values;
}

module.exports = defineConfig({
  e2e: {
    baseUrl: "http://127.0.0.1:5000",
    specPattern: "cypress/e2e/**/*.feature",
    screenshotOnRunFailure: true,
    video: false,

    async setupNodeEvents(on, config) {
      await addCucumberPreprocessorPlugin(on, config);
      on("file:preprocessor", createBundler({ plugins: [createEsbuildPlugin(config)] }));

      const root = config.projectRoot;
      const python = process.env.PYTHON || "python";
      const pythonEnv = { ...process.env, PYTHONPATH: root };
      config.env.SEED_PASSWORD = process.env.SEED_PASSWORD || readDotEnv(root).SEED_PASSWORD;

      on("task", {
        // Fresh sample data before every scenario, so scenarios do not affect each other
        resetDatabase() {
          execFileSync(python, ["-m", "flask", "--app", "app", "seed"], {
            cwd: root,
            env: pythonEnv,
            stdio: "pipe",
          });
          return null;
        },

        // Look up a booking in the database (id, status, times)
        findBooking({ assetTag, userName = "" }) {
          const output = execFileSync(
            python,
            ["cypress/support/find_booking.py", assetTag, userName],
            { cwd: root, env: pythonEnv },
          );
          const lastLine = output.toString().trim().split(/\r?\n/).pop();
          return JSON.parse(lastLine);
        },
      });

      return config;
    },
  },
});
