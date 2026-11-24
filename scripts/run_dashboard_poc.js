"use strict";

const http = require("http");
const fs = require("fs");
const path = require("path");

const dashboardRoot = path.resolve(__dirname, "../src/tanit_sense/dashboard");
const port = Number.parseInt(process.env.TANIT_POC_PORT || "8000", 10);
const host = "127.0.0.1";

const contentTypes = {
  ".css": "text/css; charset=utf-8",
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
};

function resolveAsset(urlPath) {
  // Strip query string if present
  const cleanPath = urlPath.split("?")[0];

  if (cleanPath === "/" || cleanPath === "/dashboard" || cleanPath === "/dashboard/" || cleanPath === "/index.html") {
    return path.join(dashboardRoot, "index.html");
  }

  let requestedName = null;
  const staticPrefix = "/dashboard/static/";
  const dashboardPrefix = "/dashboard/";

  if (cleanPath.startsWith(staticPrefix)) {
    requestedName = decodeURIComponent(cleanPath.slice(staticPrefix.length));
  } else if (cleanPath.startsWith(dashboardPrefix)) {
    requestedName = decodeURIComponent(cleanPath.slice(dashboardPrefix.length));
  } else if (cleanPath.startsWith("/")) {
    requestedName = decodeURIComponent(cleanPath.slice(1));
  }

  if (!requestedName || requestedName !== path.basename(requestedName)) return null;
  const targetPath = path.join(dashboardRoot, requestedName);
  return fs.existsSync(targetPath) ? targetPath : null;
}

const server = http.createServer((request, response) => {
  const requestUrl = new URL(request.url, `http://${host}:${port}`);
  const assetPath = resolveAsset(requestUrl.pathname);

  if (!assetPath) {
    response.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
    response.end("Not found: " + requestUrl.pathname);
    return;
  }

  fs.readFile(assetPath, (error, contents) => {
    if (error) {
      response.writeHead(error.code === "ENOENT" ? 404 : 500, {
        "Content-Type": "text/plain; charset=utf-8",
      });
      response.end(error.code === "ENOENT" ? "Not found" : "Unable to load the POC");
      return;
    }

    response.writeHead(200, {
      "Cache-Control": "no-cache, no-store, must-revalidate, max-age=0",
      "Pragma": "no-cache",
      "Expires": "0",
      "Access-Control-Allow-Origin": "*",
      "Content-Type": contentTypes[path.extname(assetPath).toLowerCase()] || "application/octet-stream",
    });
    response.end(contents);
  });
});

server.on("error", (error) => {
  if (error.code === "EADDRINUSE") {
    console.error(`Port ${port} is already in use. Set another port with $env:TANIT_POC_PORT.`);
  } else {
    console.error(error.message);
  }
  process.exitCode = 1;
});

server.listen(port, host, () => {
  console.log("Tanit-Sense UX POC is running.");
  console.log(`Open http://${host}:${port}/dashboard`);
  console.log("Press Ctrl+C to stop the server.");
});

process.on("SIGINT", () => {
  server.close(() => process.exit(0));
});
