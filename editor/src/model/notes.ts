// The notes of an SBML model are XHTML: keep their text and its basic markup,
// drop every other element and attribute, so that they can be shown as HTML.

const ALLOWED = new Set([
  "a",
  "b",
  "blockquote",
  "br",
  "code",
  "div",
  "em",
  "h1",
  "h2",
  "h3",
  "h4",
  "h5",
  "h6",
  "hr",
  "i",
  "li",
  "ol",
  "p",
  "pre",
  "span",
  "strong",
  "sub",
  "sup",
  "table",
  "tbody",
  "td",
  "th",
  "thead",
  "tr",
  "ul",
]);

/** elements whose content is dropped with them */
const DROPPED = new Set(["script", "style", "iframe", "object", "embed", "template"]);

function clean(node: Node, into: Node, doc: Document): void {
  for (const child of Array.from(node.childNodes)) {
    if (child.nodeType === Node.TEXT_NODE) {
      into.appendChild(doc.createTextNode(child.textContent ?? ""));
      continue;
    }
    if (child.nodeType !== Node.ELEMENT_NODE) continue;
    const element = child as Element;
    const tag = element.localName.toLowerCase();
    if (DROPPED.has(tag)) continue;
    if (!ALLOWED.has(tag)) {
      // keep the content of an element which is not allowed, e.g. body
      clean(element, into, doc);
      continue;
    }
    const copy = doc.createElement(tag);
    if (tag === "a") {
      const href = element.getAttribute("href") ?? "";
      if (/^https?:\/\//i.test(href)) {
        copy.setAttribute("href", href);
        copy.setAttribute("target", "_blank");
        copy.setAttribute("rel", "noopener noreferrer");
      }
    }
    clean(element, copy, doc);
    into.appendChild(copy);
  }
}

/** Get safe HTML of the XHTML notes of a model, empty for none. */
export function sanitize(notes: string): string {
  if (!notes.trim()) return "";
  const parsed = new DOMParser().parseFromString(notes, "text/html");
  const out = document.implementation.createHTMLDocument("");
  const root = out.createElement("div");
  clean(parsed.body, root, out);
  return root.innerHTML.trim();
}
