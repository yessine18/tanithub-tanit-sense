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
  if (urlPath === "/" || urlPath === "/dashboard" || urlPath === "/dashboard/") {
    return path.join(dashboardRoot, "index.html");
  }

  const prefix = "/dashboard/static/";
  if (!urlPath.startsWith(prefix)) return null;

  const requestedName = decodeURIComponent(urlPath.slice(prefix.length));
  if (!requestedName || requestedName !== path.basename(requestedName)) return null;
  return path.join(dashboardRoot, requestedName);
}

const server = http.createServer((request, response) => {
  const requestUrl = new URL(request.url, `http://${host}:${port}`);
  const assetPath = resolveAsset(requestUrl.pathname);

  if (!assetPath) {
    response.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
    response.end("Not found");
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
      "Cache-Control": "no-store",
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
