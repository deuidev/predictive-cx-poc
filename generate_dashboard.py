# Predictive CX – GPT-5 Frontend POC (with overlay sidebar + GitHub Pages index)
# ----------------------------------------------------------------------------
# Conceptual proof of concept demonstrating how prompting AI can generate a
# Predictive CX dashboard in minutes.
#
# Guardrails:
# - Sample / placeholder data only
# - Session-level only (no PII)
# - Advisory, non-production
# - Intended for exploration and feedback

import os
import re
import json
import base64
import webbrowser
from pathlib import Path
from datetime import datetime
from typing import Optional, Tuple, Dict

from dotenv import load_dotenv
from openai import OpenAI


# ----------------------------
# Helpers
# ----------------------------

def require_env(name: str) -> str:
    val = os.getenv(name)
    if not val:
        raise SystemExit(
            f"Missing environment variable: {name}\n"
            f"- Create a .env file with {name}=...\n"
            f"- Or set it in your terminal session."
        )
    return val


def safe_slug(name: str) -> str:
    name = name.strip().lower()
    name = re.sub(r"[^a-z0-9_\-]+", "_", name)
    name = re.sub(r"_+", "_", name).strip("_")
    return name or "output"


def prettify_label(stem: str) -> str:
    # convert "predictive_cx_dashboard__foo_bar" -> "predictive cx dashboard — foo bar"
    label = stem.replace("__", " — ").replace("_", " ")
    label = re.sub(r"\s+", " ", label).strip()
    return label


def extract_html(text: str) -> str:
    """Extract an HTML code block from model output; fallback to the largest code block; else raw text."""
    html_blocks = re.findall(r"```html\s*(.*?)\s*```", text, flags=re.DOTALL | re.IGNORECASE)
    if html_blocks:
        return max(html_blocks, key=len).strip()

    any_blocks = re.findall(r"```\s*(.*?)\s*```", text, flags=re.DOTALL)
    if any_blocks:
        return max(any_blocks, key=len).strip()

    return text.strip()


def ensure_html_document(html: str, title: str = "Predictive CX Dashboard") -> str:
    """
    If the model returns a fragment (no <html>), wrap it in a valid doc so our sidebar injection is stable.
    """
    if re.search(r"<html\b", html, flags=re.IGNORECASE):
        return html

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{title}</title>
</head>
<body>
{html}
</body>
</html>
""".strip()


def save_html(html: str, filename: str) -> Path:
    outputs = Path.cwd() / "outputs"
    outputs.mkdir(parents=True, exist_ok=True)

    if not filename.lower().endswith(".html"):
        filename += ".html"

    path = outputs / filename
    path.write_text(html, encoding="utf-8")
    return path


def encode_image_to_data_url(image_path: str) -> str:
    p = Path(image_path)
    if not p.exists():
        raise SystemExit(f"STYLE_IMAGE_PATH not found: {p.resolve()}")

    ext = p.suffix.lower()
    if ext == ".png":
        mime = "image/png"
    elif ext in [".jpg", ".jpeg"]:
        mime = "image/jpeg"
    elif ext == ".webp":
        mime = "image/webp"
    else:
        raise SystemExit(f"Unsupported image type for STYLE_IMAGE_PATH: {ext} (use png/jpg/jpeg/webp)")

    b64 = base64.b64encode(p.read_bytes()).decode("utf-8")
    return f"data:{mime};base64,{b64}"


def build_input(prompt: str, style_image_path: Optional[str]) -> list:
    content = [{"type": "input_text", "text": prompt}]
    if style_image_path:
        data_url = encode_image_to_data_url(style_image_path)
        content.append({"type": "input_image", "image_url": data_url, "detail": "auto"})
    return [{"role": "user", "content": content}]


# ----------------------------
# Overlay Sidebar + Index
# ----------------------------

SIDEBAR_CSS = """
/* SG_DASH_INJECTED_STYLE_v1 */
/* --- Auto Dashboard Sidebar (injected, OVERLAY) --- */
:root { --sg-sidebar-w: 280px; }

.sgDashNav {
  position: fixed;
  top: 0; left: 0;
  width: var(--sg-sidebar-w);
  height: 100vh;
  background: #ffffff;
  border-right: 1px solid rgba(0,0,0,0.08);
  padding: 14px 14px 18px;
  box-sizing: border-box;
  overflow: auto;
  z-index: 9999;
  font-family: system-ui, -apple-system, Segoe UI, Roboto, Arial, sans-serif;

  /* overlay + hidden by default */
  transform: translateX(-100%);
  transition: transform 160ms ease;
  box-shadow: 8px 0 24px rgba(0,0,0,0.12);
}

.sgDashNav.sgOpen { transform: translateX(0); }

.sgDashNav h3 {
  margin: 0 0 10px;
  font-size: 14px;
  letter-spacing: 0.2px;
}

.sgDashNav a {
  color: inherit;
  text-decoration: none;
}

.sgDashNav .sgDashMeta {
  font-size: 12px;
  color: rgba(0,0,0,0.60);
  margin: 2px 0 12px;
}

.sgDashNav .sgDashList {
  list-style: none;
  padding: 0;
  margin: 0;
  display: grid;
  gap: 8px;
}

.sgDashNav .sgDashList a {
  display: block;
  padding: 8px 10px;
  border: 1px solid rgba(0,0,0,0.08);
  border-radius: 10px;
  background: rgba(0,0,0,0.02);
  font-size: 13px;
  line-height: 1.2;
}

.sgDashNav .sgDashList a:hover {
  background: rgba(0,0,0,0.05);
}

.sgDashNav .sgDashList a.sgActive {
  border-color: rgba(0,0,0,0.18);
  background: rgba(0,0,0,0.06);
  font-weight: 600;
}

.sgDashNav .sgDashActions {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.sgDashNav .sgDashBtn {
  flex: 1;
  font-size: 12px;
  padding: 8px 10px;
  border-radius: 10px;
  border: 1px solid rgba(0,0,0,0.10);
  background: white;
  cursor: pointer;
}

.sgDashNav .sgDashBtn:hover { background: rgba(0,0,0,0.03); }

.sgDashNav .sgDashFoot {
  margin-top: 14px;
  font-size: 11px;
  color: rgba(0,0,0,0.55);
}

.sgDashFab {
  position: fixed;
  left: 12px;
  bottom: 12px;
  z-index: 10000;
  border: 1px solid rgba(0,0,0,0.12);
  background: #ffffff;
  border-radius: 999px;
  padding: 10px 12px;
  font-family: system-ui, -apple-system, Segoe UI, Roboto, Arial, sans-serif;
  font-size: 13px;
  cursor: pointer;
  box-shadow: 0 6px 18px rgba(0,0,0,0.12);
}

.sgDashBackdrop {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.18);
  z-index: 9998;
  opacity: 0;
  pointer-events: none;
  transition: opacity 160ms ease;
}

.sgDashBackdrop.sgOn {
  opacity: 1;
  pointer-events: auto;
}
"""

SIDEBAR_JS = r"""
/* SG_DASH_INJECTED_SCRIPT_v1 */
(function () {
  const MANIFEST = "./manifest.json";
  const current = (location.pathname.split("/").pop() || "").toLowerCase();

  function el(tag, attrs, children) {
    const n = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(k => n.setAttribute(k, attrs[k]));
    (children || []).forEach(c => n.appendChild(typeof c === "string" ? document.createTextNode(c) : c));
    return n;
  }

  function openNav(nav, backdrop) {
    nav.classList.add("sgOpen");
    backdrop.classList.add("sgOn");
  }

  function closeNav(nav, backdrop) {
    nav.classList.remove("sgOpen");
    backdrop.classList.remove("sgOn");
  }

  function injectSidebar(items) {
    const nav = el("aside", { class: "sgDashNav", id: "sgDashNav" });
    const backdrop = el("div", { class: "sgDashBackdrop", id: "sgDashBackdrop" });
    const fab = el("button", { class: "sgDashFab", type: "button", "aria-controls": "sgDashNav" }, ["☰ Dashboards"]);

    const title = el("h3", null, ["Dashboards (POC)"]);
    const meta = el("div", { class: "sgDashMeta" }, ["Auto-generated links • GitHub Pages friendly"]);

    const actions = el("div", { class: "sgDashActions" }, [
      el("a", { class: "sgDashBtn", href: "./index.html" }, ["Index"]),
      el("button", { class: "sgDashBtn", type: "button" }, ["Refresh"])
    ]);

    actions.querySelector("button").addEventListener("click", () => location.reload());

    const list = el("ul", { class: "sgDashList" });

    items.forEach(it => {
      const a = el("a", { href: it.file }, [it.label]);
      if ((it.file || "").toLowerCase() === current) a.classList.add("sgActive");

      // Close drawer immediately on click (so it isn't "in the way" on the next page)
      a.addEventListener("click", () => closeNav(nav, backdrop));

      list.appendChild(el("li", null, [a]));
    });

    const foot = el("div", { class: "sgDashFoot" }, [
      "Tip: commit the outputs/ folder to GitHub, then enable Pages."
    ]);

    // Close button row (optional)
    const closeRow = el("div", { class: "sgDashActions" }, [
      el("button", { class: "sgDashBtn", type: "button" }, ["Close"]),
      el("span", { style: "flex:1" }, [])
    ]);
    closeRow.querySelector("button").addEventListener("click", () => closeNav(nav, backdrop));

    nav.appendChild(title);
    nav.appendChild(meta);
    nav.appendChild(actions);
    nav.appendChild(closeRow);
    nav.appendChild(list);
    nav.appendChild(foot);

    // Events
    fab.addEventListener("click", () => openNav(nav, backdrop));
    backdrop.addEventListener("click", () => closeNav(nav, backdrop));
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") closeNav(nav, backdrop);
    });

    document.body.appendChild(backdrop);
    document.body.appendChild(nav);
    document.body.appendChild(fab);

    // Optional: auto-open on index page (nice for first impression)
    if (current === "index.html" || current === "") {
      openNav(nav, backdrop);
    }
  }

  fetch(MANIFEST, { cache: "no-store" })
    .then(r => r.json())
    .then(data => {
      const items = Array.isArray(data.items) ? data.items : [];
      injectSidebar(items);
    })
    .catch(() => {
      // Fail silent: don't break dashboards if manifest isn't there yet
    });
})();
"""


def inject_sidebar(html: str) -> str:
    """
    Inject CSS + JS for overlay sidebar using outputs/manifest.json.

    Removes:
      - any prior injected blocks with our marker
      - any prior injected blocks with our IDs
      - any prior injected blocks that contain sgDashNav / manifest.json (legacy)
    so we never duplicate, while preserving the dashboard's own CSS/JS.
    """
    html = ensure_html_document(html, title="Predictive CX Dashboard — Concept (POC)")

    # 1) Remove by marker (new system)
    html = re.sub(
        r"<style[^>]*>[\s\S]*?SG_DASH_INJECTED_STYLE_v1[\s\S]*?</style>\s*",
        "",
        html,
        flags=re.IGNORECASE,
    )
    html = re.sub(
        r"<script[^>]*>[\s\S]*?SG_DASH_INJECTED_SCRIPT_v1[\s\S]*?</script>\s*",
        "",
        html,
        flags=re.IGNORECASE,
    )

    # 2) Remove by ID (some runs injected IDs without marker)
    html = re.sub(
        r'<style[^>]*\bid=["\']sgDashInjectedStyle["\'][^>]*>.*?</style>\s*',
        "",
        html,
        flags=re.IGNORECASE | re.DOTALL,
    )
    html = re.sub(
        r'<script[^>]*\bid=["\']sgDashInjectedScript["\'][^>]*>.*?</script>\s*',
        "",
        html,
        flags=re.IGNORECASE | re.DOTALL,
    )

    # 3) Remove legacy injected blocks WITHOUT id/marker (but sidebar-specific)
    #    These blocks contain ".sgDashNav" or "manifest.json". This avoids touching dashboard CSS.
    html = re.sub(
        r"<style(?![^>]*\bid=)[^>]*>[\s\S]*?\.sgDashNav[\s\S]*?</style>\s*",
        "",
        html,
        flags=re.IGNORECASE,
    )
    html = re.sub(
        r"<script(?![^>]*\bid=)[^>]*>[\s\S]*?manifest\.json[\s\S]*?</script>\s*",
        "",
        html,
        flags=re.IGNORECASE,
    )

    # Inject fresh blocks (with IDs + marker included in constants)
    style_tag = f'<style id="sgDashInjectedStyle">\n{SIDEBAR_CSS}\n</style>\n'
    script_tag = f'<script id="sgDashInjectedScript">\n{SIDEBAR_JS}\n</script>\n'

    if re.search(r"</head>", html, flags=re.IGNORECASE):
        html = re.sub(r"</head>", style_tag + "</head>", html, flags=re.IGNORECASE, count=1)
    else:
        html = style_tag + html

    if re.search(r"</body>", html, flags=re.IGNORECASE):
        html = re.sub(r"</body>", script_tag + "</body>", html, flags=re.IGNORECASE, count=1)
    else:
        html = html + "\n" + script_tag

    return html


def build_manifest(outputs_dir: Path) -> Dict:
    files = sorted(
        outputs_dir.glob("*.html"),
        key=lambda p: p.stat().st_mtime,
        reverse=True
    )

    items = []
    for p in files:
        if p.name.lower() == "index.html":
            continue
        items.append({
            "file": p.name,
            "label": prettify_label(p.stem),
            "updated": datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds")
        })

    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "items": items
    }


def write_manifest(outputs_dir: Path) -> Path:
    data = build_manifest(outputs_dir)
    path = outputs_dir / "manifest.json"
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return path


def write_index(outputs_dir: Path) -> Path:
    """
    Simple launcher page that uses the same overlay sidebar.
    """
    index_html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>Predictive CX Dashboards — Index</title>
  <style>{SIDEBAR_CSS}</style>
</head>
<body>
  <main style="padding:24px;">
    <h1 style="margin:0 0 10px; font-family:system-ui,Segoe UI,Roboto,Arial;">Predictive CX Dashboards</h1>
    <p style="margin:0; color:rgba(0,0,0,0.65); font-family:system-ui,Segoe UI,Roboto,Arial;">
      Open the dashboard drawer (bottom-left) to switch views. All outputs are sample/POC.
    </p>
  </main>

  <script>{SIDEBAR_JS}</script>
</body>
</html>
"""
    path = outputs_dir / "index.html"
    path.write_text(index_html, encoding="utf-8")
    return path


def refresh_gallery(outputs_dir: Path) -> None:
    # Write manifest + index every time
    write_manifest(outputs_dir)
    write_index(outputs_dir)


# ----------------------------
# OpenAI generation
# ----------------------------

def generate_dashboard(
    client: OpenAI,
    prompt: str,
    filename: str,
    style_image_path: Optional[str] = None,
    model: Optional[str] = None,
) -> Path:
    chosen_model = model or os.getenv("OPENAI_MODEL", "gpt-5.2")

    resp = client.responses.create(
        model=chosen_model,
        input=build_input(prompt, style_image_path),
    )

    html = extract_html(resp.output_text)
    html = inject_sidebar(html)

    return save_html(html, filename)


def pick_prompt_source(base_prompt: str) -> Tuple[str, str]:
    """
    Returns (prompt_text, label)
    - Option 1: Use the built-in base prompt (default)
    - Option 2+: Load a prompt from prompts/*.txt
    """
    prompts_dir = Path("prompts")
    prompt_files = sorted(prompts_dir.glob("*.txt")) if prompts_dir.exists() else []

    options = ["(Built-in) Base prompt"] + [f"(File) {p.name}" for p in prompt_files]

    print("\nSelect a prompt to generate:")
    for i, opt in enumerate(options, start=1):
        print(f"  {i}) {opt}")

    choice = input(f"Enter 1-{len(options)} (default 1): ").strip()
    if not choice:
        return base_prompt, "base_prompt"

    try:
        idx = int(choice)
        if idx == 1:
            return base_prompt, "base_prompt"
        if 2 <= idx <= len(options):
            selected = prompt_files[idx - 2]
            return selected.read_text(encoding="utf-8"), selected.stem
    except ValueError:
        pass

    print("Invalid choice. Using default (base prompt).")
    return base_prompt, "base_prompt"


def reinject_existing_outputs() -> None:
    outputs_dir = Path.cwd() / "outputs"
    if not outputs_dir.exists():
        print("No outputs/ folder found. Nothing to update.")
        return

    updated = 0
    for p in outputs_dir.glob("predictive_cx_dashboard__*.html"):
        html = p.read_text(encoding="utf-8")
        html = inject_sidebar(html)  # safely replaces ONLY our injected blocks (by marker)
        p.write_text(html, encoding="utf-8")
        updated += 1

    refresh_gallery(outputs_dir)
    print(f"Re-injected sidebar into {updated} dashboard(s).")


def main():
    load_dotenv()

    if os.getenv("REINJECT_ONLY", "0") == "1":
        reinject_existing_outputs()
        return

    # Validate key exists
    require_env("OPENAI_API_KEY")

    client = OpenAI()  # reads OPENAI_API_KEY automatically

    base_prompt = """
Create a single-page web app (pure HTML/CSS/JS in ONE .html file, no build tools) titled:
“Predictive CX Dashboard — Concept (POC)”.

Layout (use a 12-col grid look, clean enterprise style):
TOP ROW: 4 metric cards:
- Sessions analyzed (sample)
- Abandonment risk trend (sample)
- Top friction signal (sample)
- Most impacted step (sample)

MIDDLE ROW (2 panels):
Left panel: “Friction Forecast” with 5 bullet signals (sample).
Right panel: “Journey Pattern Clusters” as a table with 4 rows:
Cluster name | Risk level | What it looks like (1 sentence)

BOTTOM ROW (2 panels):
Left panel: “Predicted Impact by UX Area” with 3 horizontal bars (sample %).
Right panel: “AI-Assisted Recommendations” list of 4 items with “Why” (short) and “Expected impact” (sample).

Add a small left sidebar with nav items (Overview, Journey, Signals, Recommendations) but keep it all one page.

Make it feel executive-friendly:
- lots of whitespace
- strong typography hierarchy
- subtle borders
- neutral palette

IMPORTANT:
- Label all numbers as “Sample / POC data”
- Add a footer note: “Session-level, batch-based, advisory only. Conceptual view.”
- Do NOT include any proprietary logos.
- Output MUST be a complete HTML document (doctype, html, head, body).
- Include ALL CSS in a <style> tag in <head>.
- Do not link external CSS files.
- Do not omit styles.
""".strip()

    modifier_prompt, prompt_label = pick_prompt_source(base_prompt)
    prompt_text = base_prompt

    if prompt_label != "base_prompt":
        prompt_text = f"""{base_prompt}

--- CONTEXTUAL FOCUS ---
The following instructions refine the dashboard emphasis but MUST NOT
change the requirement to output a complete HTML dashboard UI.

{modifier_prompt}
"""

    style_img = os.getenv("STYLE_IMAGE_PATH")  # optional env var
    model = os.getenv("OPENAI_MODEL", "gpt-5.2")

    slug = safe_slug(prompt_label)
    filename = f"predictive_cx_dashboard__{slug}.html"

    out = generate_dashboard(
        client=client,
        prompt=prompt_text,
        filename=filename,
        style_image_path=style_img if style_img else None,
        model=model,
    )

    # Refresh gallery (manifest + index)
    outputs_dir = Path.cwd() / "outputs"
    refresh_gallery(outputs_dir)

    # Open the generated dashboard
    if os.getenv("OPEN_BROWSER", "1") != "0":
        webbrowser.open(out.resolve().as_uri())

    print(f"\nGenerated: {out}")
    print(f"Index:      {outputs_dir / 'index.html'}")
    print(f"Manifest:   {outputs_dir / 'manifest.json'}\n")


if __name__ == "__main__":
    main()
