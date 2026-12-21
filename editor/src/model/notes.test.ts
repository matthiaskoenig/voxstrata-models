import { describe, expect, it } from "vitest";

import { sanitize } from "./notes";

describe("notes", () => {
  it("keeps the text and the basic markup of XHTML notes", () => {
    const notes =
      '<notes><body xmlns="http://www.w3.org/1999/xhtml"><h1>Model</h1>' +
      '<p class="x" onclick="alert(1)">A <b>cell</b> <a href="https://example.org">link</a></p>' +
      "<ul><li>one</li></ul></body></notes>";
    expect(sanitize(notes)).toBe(
      '<h1>Model</h1><p>A <b>cell</b> <a href="https://example.org" target="_blank" ' +
        'rel="noopener noreferrer">link</a></p><ul><li>one</li></ul>',
    );
  });

  it("drops scripts, styles, unsafe links and empty notes", () => {
    expect(sanitize("<p>a<script>alert(1)</script><style>p{}</style></p>")).toBe("<p>a</p>");
    expect(sanitize('<a href="javascript:alert(1)">x</a>')).toBe("<a>x</a>");
    expect(sanitize('<img src="x" onerror="alert(1)">')).toBe("");
    expect(sanitize("  ")).toBe("");
  });
});
