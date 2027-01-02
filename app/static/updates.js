// Update notices and "What's New": the parts every Auto app shares. Keep this file identical in
// AutoExtract, AutoCompress, AutoDate and AutoLAME; each page adds its own buttons and dialog around it.
// Release and changelog text is turned into elements here and never parsed as HTML.
"use strict";
window.AppUpdates = (() => {
  const el = (tag, cls, ...kids) => { const e = document.createElement(tag); if (cls) e.className = cls; e.append(...kids); return e; };

  // **bold**, *italic*, `code` and [text](https://...) inside one line
  function inline(text) {
    const out = [], re = /\*\*(.+?)\*\*|`([^`]+)`|\[([^\]]+)\]\((https:\/\/[^)\s]+)\)|\*([^*\s][^*]*?)\*/g;
    let last = 0, m;
    while ((m = re.exec(text))) {
      if (m.index > last) out.push(text.slice(last, m.index));
      if (m[1] !== undefined) out.push(el("strong", "", m[1]));
      else if (m[2] !== undefined) out.push(el("code", "", m[2]));
      else if (m[3] !== undefined) { const a = el("a", "", m[3]); a.href = m[4]; a.target = "_blank"; a.rel = "noopener"; out.push(a); }
      else out.push(el("em", "", m[5]));
      last = re.lastIndex;
    }
    if (last < text.length) out.push(text.slice(last));
    return out;
  }

  // Changelog text (bullets, "### " headings, paragraphs) -> elements
  function render(text, tidy) {
    const box = el("div", "wn-text");
    let list = null, item = null;
    for (const raw of String(text || "").split(/\r?\n/)) {
      const line = raw.trimEnd();
      if (!line.trim()) { item = null; continue; }
      const b = /^\s*[-*] (.*)$/.exec(line);
      const t = (s) => tidy ? tidy(s) : s;
      if (b) {
        if (!list) { list = el("ul"); box.append(list); }
        item = el("li", "", ...inline(t(b[1]))); list.append(item);
      } else if (/^#{1,6} /.test(line)) {
        list = item = null; box.append(el("h4", "", ...inline(t(line.replace(/^#+ /, "")))));
      } else if (item && /^\s+/.test(raw)) {
        item.append(" ", ...inline(line.trim()));          // a bullet continued on the next line
      } else {
        list = item = null; box.append(el("p", "", ...inline(line)));
      }
    }
    return box;
  }

  // Releases with from < build <= to, newest first; a line already shown for a newer build is left out
  // (several builds on one day share their changelog section), and a build with nothing left is skipped.
  function between(state, from, to) {
    const seen = new Set(), out = [];
    for (const r of (state && state.releases) || []) {
      if (!(r.build > from && r.build <= to)) continue;
      const lines = r.notes.split(/\r?\n/).filter((l) => {
        const k = l.trim(); if (!k || k.startsWith("#")) return false;
        if (seen.has(k)) return false; seen.add(k); return true;
      });
      if (lines.length) out.push({ ...r, notes: lines.join("\n") });
    }
    return out;
  }

  // The build this browser saw last time (0 = never); markSeen remembers the current one.
  function lastSeen(prefix) {
    try { return parseInt(localStorage.getItem(prefix + "-seen-build") || "0", 10) || 0; } catch (e) { return 0; }
  }
  function markSeen(prefix, build) { try { if (build) localStorage.setItem(prefix + "-seen-build", String(build)); } catch (e) { /* private window */ } }
  const hidden = (prefix, build) => { try { return localStorage.getItem(prefix + "-update-hidden") === String(build); } catch (e) { return false; } };
  const hide = (prefix, build) => { try { localStorage.setItem(prefix + "-update-hidden", String(build)); } catch (e) { /* private window */ } };

  // Sections for the What's New dialog. kind: "available" (builds after the installed one), "updated"
  // (builds since the one this browser saw before) or "installed" (the newest changelog sections in the image).
  function sections(state, kind, prev) {
    if (kind === "available") return between(state, state.build, Infinity).map((r) => ({ title: "Build " + r.build, date: r.date, notes: r.notes, url: r.url }));
    if (kind === "updated") {
      const s = between(state, prev, state.build).map((r) => ({ title: "Build " + r.build, date: r.date, notes: r.notes, url: r.url }));
      if (s.length) return s;
    }
    return (state.installed || []).map((c) => ({ title: c.title, date: "", notes: c.notes, url: "" }));
  }

  return { render, between, sections, lastSeen, markSeen, hidden, hide };
})();
