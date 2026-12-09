import { cp, mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const themeRoot = fileURLToPath(new URL("../", import.meta.url));
const modules = join(themeRoot, "node_modules");
const staticRoot = join(themeRoot, "static/theme/vendor");

await mkdir(join(staticRoot, "fontawesome/css"), { recursive: true });
await mkdir(join(staticRoot, "fontawesome/webfonts"), { recursive: true });
await mkdir(join(staticRoot, "lucide"), { recursive: true });

const fontawesomeCssPath = join(modules, "@fortawesome/fontawesome-free/css/all.min.css");
const fontawesomeCss = await readFile(fontawesomeCssPath, "utf8");
await writeFile(join(staticRoot, "fontawesome/css/all.min.css"), fontawesomeCss);
await cp(
  join(modules, "@fortawesome/fontawesome-free/webfonts"),
  join(staticRoot, "fontawesome/webfonts"),
  { recursive: true },
);

const lucideCandidates = [
  join(modules, "lucide/dist/umd/lucide.min.js"),
  join(modules, "lucide/dist/umd/lucide.js"),
];
let lucidePath;
for (const candidate of lucideCandidates) {
  try {
    await readFile(candidate);
    lucidePath = candidate;
    break;
  } catch {
    // Try the next known UMD distribution path.
  }
}
if (!lucidePath) {
  throw new Error("Lucide UMD bundle was not found in the installed package.");
}
await mkdir(dirname(join(staticRoot, "lucide/lucide.min.js")), { recursive: true });
await cp(lucidePath, join(staticRoot, "lucide/lucide.min.js"));

// Scripts de l'application (sources dans static_src/js) : copiés tels quels, sans transformation.
await cp(join(themeRoot, "static_src/js"), join(themeRoot, "static/theme/js"), { recursive: true });
