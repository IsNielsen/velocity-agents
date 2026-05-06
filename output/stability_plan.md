NOTION_TASK_ID: 34268e35-f39f-8181-ba21-dbd227a813a1
TASK_TITLE: Ensure VerumApi is deployed and accessible via fly.io
TARGET_REPO: VerumApi

**Implementation Plan: VerumApi Deployment to Fly.io**

This plan details the necessary steps to deploy the VerumApi (Hono/Node.js) to Fly.io, ensuring it is accessible, scalable, and secure.

---

**1. VerumApi Repository Changes**

*   **File to Create:** `fly.toml`
    *   **Path:** `VerumApi/fly.toml`
    *   **Content (Example):**
        ```toml
        app = "verumapi"
        primary_region = "iad" # Or chosen primary region

        [build]
          builder = "docker"

        [env]
          # Environment variables to be passed to the application
          # These will be set as Fly.io secrets.
          # Example: SUPABASE_URL = "value"
          # Example: SUPABASE_ANON_KEY = "value"
          # Example: VERUM_API_SECRET = "value" # Used for signing receipts

        [http_service]
          internal_port = 3000 # Must match the port your Hono app listens on
          force_https = true
          auto_stop_machines = true
          auto_start_machines = true
          min_machines_running = 1 # Or more for higher availability
          processes = ["app"]

        # Health checks (adjust as needed based on an actual health endpoint)
        [checks]
          [checks.http_health]
            port = 3000
            path = "/health" # Create a simple health check endpoint in your Hono app
            interval = "10s"
            timeout = "5s"
            grace_period = "5s"
            restart_limit = 0
        ```
    *   **Purpose:** Configures the Fly.io application, specifying build process, environment variables, HTTP service settings, and health checks.

*   **File to Create:** `Dockerfile`
    *   **Path:** `VerumApi/Dockerfile`
    *   **Content (Example - Multi-stage build):**
        ```dockerfile
        # --- Build Stage ---
        FROM node:20-alpine as builder

        WORKDIR /app

        # Copy package.json and package-lock.json and install dependencies
        COPY package*.json ./
        RUN npm ci --only=production

        # Copy source code and build TypeScript
        COPY . .
        RUN npm run build

        # --- Production Stage ---
        FROM node:20-alpine

        WORKDIR /app

        # Copy production dependencies from builder stage
        COPY --from=builder /app/node_modules ./node_modules
        # Copy compiled application code
        COPY --from=builder /app/dist ./dist
        # Copy package.json for start script
        COPY package.json ./

        # Expose the port your Hono app listens on
        EXPOSE 3000

        # Command to run the application
        CMD [ "npm", "start" ]
        ```
    *   **Purpose:** Defines the Docker image for the VerumApi application, including dependency installation and compilation, optimized for production deployment.

*   **File to Modify:** `package.json`
    *   **Path:** `VerumApi/package.json`
    *   **Key Changes:**
        *   Ensure a `build` script exists for TypeScript compilation (e.g., `"build": "tsc"`).
        *   Ensure a `start` script exists to run the compiled JavaScript (e.g., `"start": "node dist/index.js"`).
        ```json
        {
          "name": "verum-api",
          "version": "1.0.0",
          "description": "Verum Biometric Fraud Prevention API",
          "main": "dist/index.js",
          "scripts": {
            "build": "tsc",
            "start": "node dist/index.js",
            "dev": "tsx watch src/index.ts",
            "test": "vitest"
          },
          // ... other fields
        }
        ```
    *   **Purpose:** Provides standard scripts for building and starting the application within the Docker environment.

*   **File to Modify:** `src/index.ts` (or main application entry file)
    *   **Path:** `VerumApi/src/index.ts`
    *   **Key Changes:**
        *   Ensure the Hono application binds to `0.0.0.0` and uses `process.env.PORT` for its listening port.
        *   Add a simple `/health` endpoint for Fly.io health checks.
        ```typescript
        import { Hono } from 'hono';
        import { serve } from '@hono/node-server';
        // ... other imports

        const app = new Hono();

        // Existing API endpoints:
        // app.post('/vouch/challenge', ...);
        // app.post('/vouch/verify', ...);

        // Add a health check endpoint
        app.get('/health', (c) => {
          return c.text('OK');
        });

        const port = parseInt(process.env.PORT || '3000', 10);
        console.log(`Server is running on http://localhost:${port}`);

        serve({
          fetch: app.fetch,
          port,
          hostname: '0.0.0.0' // Crucial for container environments
        });
        ```
    *   **Purpose:** Makes the application compatible with containerized deployments where the host assigns a dynamic port and expects binding to `0.0.0.0`. Provides a basic health check.

*   **File to Modify:** `.env.example`
    *   **Path:** `VerumApi/.env.example`
    *   **Key Changes:** Document all environment variables required by the API in production. These will be set as Fly.io secrets.
        ```
        # Supabase Configuration
        SUPABASE_URL=YOUR_SUPABASE_URL
        SUPABASE_ANON_KEY=YOUR_SUPABASE_ANON_KEY

        # Verum API Internal Secret (for signing receipts/JWTs)
        VERUM_API_SECRET=SUPER_SECRET_KEY_FOR_JWT_SIGNING

        # Other environment variables as needed for integrations
        # ...
        ```
    *   **Purpose:** Provides a clear reference for required environment variables, preventing hardcoding and aiding in secret management.

---

**2. Key Functions, API Endpoints, or DB Columns**

*   **No new API endpoints or DB columns** are added as part of the deployment process. The goal is to make existing endpoints (`/vouch/challenge`, `/vouch/verify`) accessible.
*   A new **`/health` GET endpoint** is added to `src/index.ts` for Fly.io health checks. This is a simple status check and does not expose sensitive information.

---

**3. Supabase Schema Changes**

*   **None.** Deploying the API to Fly.io does not require any changes to the Supabase database schema. The API will continue to interact with Supabase using its existing client and schema.

---

**4. Security Considerations**

1.  **Environment Variable Management:**
    *   All sensitive configurations (Supabase credentials, `VERUM_API_SECRET`, etc.) **MUST NOT** be hardcoded or committed to version control.
    *   Utilize Fly.io secrets (`flyctl secrets set KEY=VALUE`) to inject these variables securely into the running containers. These are accessible via `process.env`.
2.  **Network Access Control (Fly.io Firewall):**
    *   Fly.io handles port exposure and TLS termination. Ensure `fly.toml`'s `http_service` correctly specifies `force_https = true` to enforce encrypted communication.
    *   Review Fly.io's default network security rules. For this API, only standard HTTP/HTTPS ports (80/443, internally mapped to `internal_port`) should be open to the public internet.
3.  **TLS/SSL Enforcement:**
    *   Fly.io automatically provisions and manages TLS certificates for custom domains. Ensure traffic is always served over HTTPS, as enforced by `force_https = true` in `fly.toml`.
4.  **Rate Limiting:**
    *   Implement rate limiting on the VerumApi, particularly for the `/vouch/challenge` endpoint, to prevent abuse and denial-of-service attacks. This can be done using a Hono middleware or an external service (e.g., Cloudflare, if applicable).
5.  **Robust Health Checks:**
    *   The `/health` endpoint and `checks` configuration in `fly.toml` are critical. Ensure the health check accurately reflects the application's ability to serve requests (e.g., checking database connectivity, not just process uptime).
6.  **Immutable Deployments:**
    *   Fly.io's deployment model with Docker ensures immutable infrastructure, meaning each deployment creates a new, consistent environment. This reduces configuration drift and simplifies rollbacks.
7.  **Logging and Monitoring:**
    *   Implement structured logging within the Hono application (e.g., using `pino` or `winston`).
    *   Integrate with a monitoring solution (e.g., Datadog, Grafana Cloud, or Fly.io's native metrics) to observe API performance, error rates, and potential security anomalies in real-time.
8.  **Principle of Least Privilege:**
    *   Ensure the running API container and its associated processes operate with the minimum necessary permissions required for its function. Avoid running as root.
9.  **Vulnerability Scanning:**
    *   Integrate automated Docker image scanning into the CI/CD pipeline to detect known vulnerabilities in base images and application dependencies before deployment.

---

**5. Repository for Changes**

*   All changes detailed above belong to the **VerumApi** repository.