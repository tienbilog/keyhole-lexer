// Keyhole lexer + parser UI. Talks to main.py: POST /tokenize returns the tokens, the lexical errors,
// the parser result, the parser steps and the parse tree in one answer.
(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const editor = $("editor");
  const gutter = $("gutter");
  const editorBox = $("editorBox");

  const css = getComputedStyle(document.documentElement);
  const LINE_H = parseFloat(css.getPropertyValue("--line-h"));
  const PAD_TOP = parseFloat(css.getPropertyValue("--pad-top"));

  let data = null;              // the last answer from the server
  let latest = 0;               // number of the newest request, to ignore out-of-date answers
  let badLines = new Set();     // lines with an error: shown with a pink band in the editor

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  // ---------------------------------------------------------------- editor
  function updateGutter() {
    const count = Math.max(16, editor.value.split("\n").length);
    gutter.textContent = Array.from({ length: count }, (_, i) => i + 1).join("\n");
    gutter.scrollTop = editor.scrollTop;
    drawHighlights();
  }

  function drawHighlights() {
    editorBox.querySelectorAll(".hl").forEach((band) => band.remove());
    for (const n of badLines) {
      const band = el("div", "hl");
      band.style.top = (PAD_TOP + (n - 1) * LINE_H - editor.scrollTop) + "px";
      editorBox.prepend(band);
    }
  }

  editor.addEventListener("scroll", () => { gutter.scrollTop = editor.scrollTop; drawHighlights(); });
  editor.addEventListener("input", () => { badLines = new Set(); updateGutter(); });   // old errors no longer match the text
  editor.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); run(); }
    if (e.key === "Tab" && !e.shiftKey) {                    // Tab inserts a tab instead of leaving the editor
      e.preventDefault();
      editor.setRangeText("\t", editor.selectionStart, editor.selectionEnd, "end");
      editor.dispatchEvent(new Event("input"));
    }
  });

  // ---------------------------------------------------------------- views and tabs
  function showView(name) {
    $("viewMain").hidden = name !== "main";
    $("viewTree").hidden = name !== "tree";
    $("viewAll").hidden = name !== "all";
  }

  function showTab(name) {
    $("tabLexer").hidden = name !== "lexer";
    $("tabParser").hidden = name !== "parser";
    $("tabBtnLexer").classList.toggle("active", name === "lexer");
    $("tabBtnParser").classList.toggle("active", name === "parser");
  }

  document.querySelectorAll(".tab").forEach((btn) => btn.addEventListener("click", () => showTab(btn.dataset.tab)));
  $("allBtnLexer").addEventListener("click", showAll);
  $("allBtnParser").addEventListener("click", showAll);
  $("treeBtn").addEventListener("click", showTree);
  $("exitTree").addEventListener("click", () => showView("main"));
  $("exitAll").addEventListener("click", () => showView("main"));

  // ---------------------------------------------------------------- lexer results
  function fillTable(box, d) {
    box.textContent = "";
    if (!d) return;
    for (const t of d.tokens) {
      const end = t.token === "END_OF_INPUT";
      const row = el("div", "row");
      row.append(
        el("div", "ln", String(t.line)),
        el("div", end ? "dim" : "", end ? "(end of input)" : t.lexeme.replace(/\n/g, "\\n")),
        el("div", "tk", t.token)
      );
      box.append(row);
    }
    for (const e of d.errors) {
      const row = el("div", "row err");
      row.append(
        el("div", "ln", String(e.line)),
        el("div", "", e.lexeme.replace(/\n/g, "\\n")),
        el("div", "tk", "ERROR: " + e.reason)
      );
      box.append(row);
    }
  }

  // ---------------------------------------------------------------- parser results
  const capitalize = (text) => text.charAt(0).toUpperCase() + text.slice(1);

  function fillParser(box, d, withSteps) {
    box.textContent = "";
    if (!d) { box.append(el("div", "msg", "Run the code to see the parser results.")); return; }
    const p = d.parser;

    if (!p.ran) {
      const m = el("div", "msg bad", "The parser did not start: the lexer found " + d.error_count + " error(s).");
      m.append(el("div", "sub", "Fix the lexical errors first, then run again."));
      box.append(m);
      return;
    }

    if (p.ok) {
      box.append(el("div", "msg ok", "Yoohoo! No error encountered."));
    } else {
      const card = el("div", "err-card");
      const row = el("div", "err-row");
      const more = (p.error.related || []).length ? " (see also line " + p.error.related.join(", ") + ")" : "";
      row.append(el("span", "", capitalize(p.error.message)), el("span", "where", "Line " + p.error.line + more));
      card.append(el("span", "badge", "Error"), row, el("div", "err-bar", "Fix and rerun to reveal next error"));
      box.append(card);
    }

    if (withSteps) {
      box.append(el("div", "steps-title", "Parser steps (stack machine): " + p.step_count));
      const list = el("div", "steps");
      for (const s of p.steps) {
        const line = el("div");
        line.title = "stack: " + s.stack.join(" ");
        line.append(el("span", "n", String(s.n)), document.createTextNode(s.action + "   "), el("span", "nx", "next: " + s.next));
        list.append(line);
      }
      if (p.step_count > p.steps.length) {
        list.append(el("div", "more", "... " + (p.step_count - p.steps.length) + " more steps not shown"));
      }
      box.append(list);
    }
  }

  function setParserDot() {
    const dot = $("parserDot");
    dot.className = "dot";
    if (!data) return;
    dot.classList.add(!data.parser.ran ? "off" : data.parser.ok ? "ok" : "bad");
  }

  // ---------------------------------------------------------------- show everything after a run
  function showResults() {
    fillTable($("lexTable"), data);
    $("totalTokens").textContent = "Total Tokens: " + data.token_count;
    $("totalErrors").textContent = "Total Errors: " + data.error_count;

    badLines = new Set(data.errors.map((e) => e.line));
    if (data.parser.ran && !data.parser.ok) {
      badLines.add(data.parser.error.line);
      for (const n of data.parser.error.related || []) badLines.add(n);      // e.g. the block that was left open
    }
    drawHighlights();
    scrollToError();

    fillParser($("parserCard"), data, false);
    $("treeBtn").hidden = !(data.parser.ran && data.parser.tree);
    setParserDot();
  }

  // makes sure the first line with an error is visible in the editor
  function scrollToError() {
    if (!badLines.size) return;
    const top = (Math.min(...badLines) - 1) * LINE_H;
    if (top < editor.scrollTop || top > editor.scrollTop + editor.clientHeight - 3 * LINE_H) {
      editor.scrollTop = Math.max(0, top - editor.clientHeight / 3);
    }
  }

  function clearResults() {
    data = null;
    badLines = new Set();
    drawHighlights();
    $("lexTable").textContent = "";
    $("totalTokens").textContent = "Total Tokens: 0";
    $("totalErrors").textContent = "Total Errors: 0";
    fillParser($("parserCard"), null, false);
    $("treeBtn").hidden = true;
    setParserDot();
  }

  function showServerDown() {
    data = null;
    $("lexTable").textContent = "";
    $("lexTable").append(el("div", "msg bad", "Can't reach the server. Run: python3 main.py"));
    $("treeBtn").hidden = true;
    setParserDot();
  }

  function showTree() {
    const tree = data && data.parser.ran && data.parser.tree;
    const lines = tree || ["The parse tree is not available."];
    $("treeText").textContent = lines.join("\n");
    $("treeGutter").textContent = lines.map((_, i) => i + 1).join("\n");
    showView("tree");
  }

  function showAll() {
    fillTable($("allLexTable"), data);
    $("allTokens").textContent = data ? "Total Tokens: " + data.token_count : "";
    $("allErrors").textContent = data ? "Total Errors: " + data.error_count : "";
    fillParser($("allParser"), data, false);
    showView("all");
  }

  // ---------------------------------------------------------------- run
  async function run() {
    const code = editor.value;
    if (!code.trim()) { clearResults(); return; }
    const id = ++latest;
    try {
      const res = await fetch("/tokenize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ source: code })
      });
      if (!res.ok) throw new Error("Server returned " + res.status);
      const answer = await res.json();
      if (id !== latest) return;                 // ignore out-of-date answers
      data = answer;
      showResults();
    } catch (err) {
      showServerDown();
    }
  }
  $("runBtn").addEventListener("click", run);

  // ---------------------------------------------------------------- upload
  const fileInput = $("fileInput");
  $("uploadBtn").addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", () => {
    const file = fileInput.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      editor.value = reader.result;
      editor.scrollTop = 0;
      clearResults();            // old results no longer match the new text; press Run when ready
      updateGutter();
      editor.focus();
      fileInput.value = "";
    };
    reader.readAsText(file);
  });

  // ---------------------------------------------------------------- start
  updateGutter();
  clearResults();
})();