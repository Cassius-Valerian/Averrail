#!/usr/bin/env node
/**
 * Emit a license inventory for packages installed by pnpm in a workspace.
 *
 * Usage:
 *   node scripts/write_node_license_report.mjs --root /tmp/safe-modules --output reports/audit/safe-node-licenses.json
 *
 * Uses Node.js built-ins only; no additional package is installed for auditing.
 */
import fs from "node:fs";
import path from "node:path";

function parseArgs(argv) {
  const result = {};
  for (let index = 2; index < argv.length; index += 1) {
    const token = argv[index];
    if (token === "--root" || token === "--output") {
      const value = argv[index + 1];
      if (!value || value.startsWith("--")) {
        throw new Error(`Missing value for ${token}`);
      }
      result[token.slice(2)] = value;
      index += 1;
    } else {
      throw new Error(`Unknown argument: ${token}`);
    }
  }
  if (!result.root || !result.output) {
    throw new Error("Usage: node write_node_license_report.mjs --root <workspace> --output <file>");
  }
  return result;
}

function readJson(filePath) {
  try {
    return JSON.parse(fs.readFileSync(filePath, "utf8"));
  } catch (error) {
    throw new Error(`Unable to read JSON file ${filePath}: ${error.message}`);
  }
}

function normalizeLicense(value) {
  if (typeof value === "string" && value.trim()) return value.trim();
  if (Array.isArray(value)) {
    return value.map((item) => {
      if (typeof item === "string") return item;
      if (item && typeof item === "object") return item.type || item.url || JSON.stringify(item);
      return String(item);
    });
  }
  if (value && typeof value === "object") {
    return value.type || value.url || JSON.stringify(value);
  }
  return "UNKNOWN";
}

function addPackage(packageDir, packages) {
  const manifestPath = path.join(packageDir, "package.json");
  if (!fs.existsSync(manifestPath)) return;
  let manifest;
  try {
    manifest = readJson(manifestPath);
  } catch (error) {
    packages.push({
      name: path.basename(packageDir),
      version: "UNKNOWN",
      license: "UNREADABLE_PACKAGE_MANIFEST",
      error: error.message,
    });
    return;
  }
  if (!manifest.name || !manifest.version) return;
  packages.set(`${manifest.name}@${manifest.version}`, {
    name: manifest.name,
    version: manifest.version,
    license: normalizeLicense(manifest.license),
    repository: typeof manifest.repository === "string"
      ? manifest.repository
      : manifest.repository?.url || null,
    homepage: manifest.homepage || null,
  });
}

function scanNodeModules(nodeModulesPath, packages, visited = new Set()) {
  if (!fs.existsSync(nodeModulesPath)) return;
  const realPath = fs.realpathSync(nodeModulesPath);
  if (visited.has(realPath)) return;
  visited.add(realPath);

  for (const entry of fs.readdirSync(nodeModulesPath, { withFileTypes: true })) {
    if (entry.name === ".bin") continue;
    const entryPath = path.join(nodeModulesPath, entry.name);
    if (!entry.isDirectory()) continue;

    if (entry.name.startsWith("@")) {
      for (const scoped of fs.readdirSync(entryPath, { withFileTypes: true })) {
        if (!scoped.isDirectory()) continue;
        const packageDir = path.join(entryPath, scoped.name);
        addPackage(packageDir, packages);
        scanNodeModules(path.join(packageDir, "node_modules"), packages, visited);
      }
      continue;
    }

    addPackage(entryPath, packages);
    scanNodeModules(path.join(entryPath, "node_modules"), packages, visited);
  }
}

function main() {
  const args = parseArgs(process.argv);
  const workspace = path.resolve(args.root);
  const output = path.resolve(args.output);
  const store = path.join(workspace, "node_modules", ".pnpm");
  if (!fs.existsSync(store)) {
    throw new Error(`pnpm virtual store not found: ${store}`);
  }

  const packages = new Map();
  const visited = new Set();
  for (const entry of fs.readdirSync(store, { withFileTypes: true })) {
    if (!entry.isDirectory()) continue;
    scanNodeModules(path.join(store, entry.name, "node_modules"), packages, visited);
  }

  const rows = [...packages.values()].sort((left, right) =>
    left.name.localeCompare(right.name) || left.version.localeCompare(right.version)
  );
  if (rows.length === 0) {
    throw new Error("No installed pnpm packages were found; refusing to write an empty license report.");
  }

  const unknown = rows.filter((item) =>
    !item.license || item.license === "UNKNOWN" || item.license === "UNREADABLE_PACKAGE_MANIFEST"
  );
  const workspacePackage = fs.existsSync(path.join(workspace, "modules", "allowances", "package.json"))
    ? readJson(path.join(workspace, "modules", "allowances", "package.json"))
    : null;

  const report = {
    generated_at_utc: new Date().toISOString(),
    workspace: "safe-fndn/safe-modules",
    upstream_ref: "allowances/v1.0.0",
    upstream_commit: "c95f03900bff99be090dadb9de1c74b162365485",
    package_scope: "@safe-global/safe-allowance-module",
    target_package: workspacePackage
      ? {
          name: workspacePackage.name,
          version: workspacePackage.version,
          license: normalizeLicense(workspacePackage.license),
        }
      : null,
    package_count: rows.length,
    unknown_license_count: unknown.length,
    packages: rows,
    unknown_license_packages: unknown.map((item) => ({
      name: item.name,
      version: item.version,
      license: item.license,
    })),
    note: "License fields are copied from installed package metadata and require manual review for expressions, exceptions, or unknown values.",
  };

  fs.mkdirSync(path.dirname(output), { recursive: true });
  fs.writeFileSync(output, JSON.stringify(report, null, 2) + "\n", "utf8");
  console.log(`Wrote ${rows.length} package license records to ${output}`);
  if (unknown.length > 0) {
    console.warn(`Manual license review required for ${unknown.length} package(s) with missing or unreadable metadata.`);
  }
}

try {
  main();
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
