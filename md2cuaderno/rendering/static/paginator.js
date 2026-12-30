/* Paginator: cycles physical page molds, snaps elements to grid, prevents orphan headings & audits overflow */
(function (global) {
  function runNotebookLayout(config) {
    const MOLDS = config.molds || {};
    const IS_PREVIEW = Boolean(config.isPreview);
    const PREVIEW_PAGES = config.previewPages || [];
    const APPLY_HW_CAL = Boolean(config.applyHardwareCalibration);

    const raw = document.getElementById('raw-content');
    raw.style.display = 'block';
    const rawChildren = Array.from(raw.children);
    raw.remove();

    let pageCount = 0;

    function createPage() {
      pageCount++;
      const moldKeys = Object.keys(MOLDS);
      const moldCount = moldKeys.length || 1;
      const moldIndex = ((pageCount - 1) % moldCount) + 1;
      const mold = MOLDS['molde_' + moldIndex] || MOLDS[moldKeys[0]] || MOLDS['molde_1'];

      const page = document.createElement('div');
      page.className = 'page page-' + pageCount + (APPLY_HW_CAL && !IS_PREVIEW ? ' hw-calibrated' : '');
      page.style.paddingTop = mold.top_mm + 'mm';
      page.style.paddingBottom = mold.bottom_mm + 'mm';
      page.style.paddingLeft = mold.left_mm + 'mm';
      page.style.paddingRight = mold.right_mm + 'mm';

      if (IS_PREVIEW && PREVIEW_PAGES.length >= moldIndex) {
        const bgData = PREVIEW_PAGES[moldIndex - 1];
        page.style.backgroundImage = 'url("data:image/png;base64,' + bgData + '")';
        page.style.opacity = '0.94';
      }

      document.body.appendChild(page);
      return page;
    }

    function getPageAvailWidth(pageEl) {
      const pStyle = window.getComputedStyle(pageEl);
      const padL = parseFloat(pStyle.paddingLeft) || 0;
      const padR = parseFloat(pStyle.paddingRight) || 0;
      return pageEl.clientWidth - padL - padR;
    }

    function autoFitElement(el, targetMaxW) {
      if (el.scrollWidth > targetMaxW) {
        const ratio = (targetMaxW - 6) / el.scrollWidth;
        if (ratio < 0.99) {
          el.style.transformOrigin = 'top left';
          el.style.transform = 'scale(' + ratio.toFixed(3) + ')';
          el.style.width = (targetMaxW - 6) + 'px';
          el.style.overflow = 'visible';
        }
      }
      const innerKatex = el.querySelectorAll ? el.querySelectorAll('.katex-display') : [];
      innerKatex.forEach(k => {
        if (k.scrollWidth > targetMaxW) {
          const r = (targetMaxW - 8) / k.scrollWidth;
          if (r < 0.99) {
            k.style.transformOrigin = 'top left';
            k.style.transform = 'scale(' + r.toFixed(3) + ')';
            k.style.width = (targetMaxW - 8) + 'px';
          }
        }
      });
    }

    function snapToGrid(el, rowPx) {
      if (!rowPx || rowPx <= 0) return;
      const cs = window.getComputedStyle(el);
      if (cs.cssFloat && cs.cssFloat !== 'none') return;

      if (el.tagName === 'TABLE') {
        el.querySelectorAll('tr').forEach(tr => {
          const rh = tr.getBoundingClientRect().height;
          if (rh > 0) {
            const rows = Math.max(1, Math.ceil((rh - 3.0) / rowPx));
            const targetRowH = rows * rowPx;
            tr.style.height = targetRowH.toFixed(2) + 'px';
            tr.querySelectorAll('th, td').forEach(cell => {
              cell.style.height = targetRowH.toFixed(2) + 'px';
            });
          }
        });
      }

      const mt = parseFloat(cs.marginTop) || 0;
      const mb = parseFloat(cs.marginBottom) || 0;
      const h = el.getBoundingClientRect().height;
      if (h <= 0) return;
      const total = mt + h + mb;
      const target = Math.ceil((total - 0.5) / rowPx) * rowPx;
      const extra = target - total;
      if (extra > 0.25) {
        el.style.marginBottom = (mb + extra).toFixed(2) + 'px';
      }

      const parent = el.parentElement;
      if (parent && parent.classList && parent.classList.contains('page')) {
        const pCs = window.getComputedStyle(parent);
        const pRect = parent.getBoundingClientRect();
        const padT = parseFloat(pCs.paddingTop) || 0;
        const relTop = el.getBoundingClientRect().top - (pRect.top + padT);
        const rem = ((relTop % rowPx) + rowPx) % rowPx;
        if (rem > 0.8 && rem < rowPx - 0.8) {
          el.style.marginTop = (mt + (rowPx - rem)).toFixed(2) + 'px';
        }
      }
    }

    function overflowsPage(pageEl, el, maxH) {
      const pRect = pageEl.getBoundingClientRect();
      const pPadB = parseFloat(window.getComputedStyle(pageEl).paddingBottom) || 0;
      const eRect = el.getBoundingClientRect();
      return (pageEl.scrollHeight > maxH) || (eRect.bottom > (pRect.bottom - pPadB - 18));
    }

    function isHeadingEl(node) {
      return Boolean(node && /^H[1-4]$/.test(node.tagName));
    }

    function pullTrailingHeadings(pageEl) {
      const moved = [];
      while (pageEl.children.length > 0 && isHeadingEl(pageEl.lastElementChild)) {
        const prev = pageEl.lastElementChild;
        moved.unshift(prev);
        pageEl.removeChild(prev);
      }
      if (pageEl.children.length === 0 && moved.length > 0) {
        moved.forEach(h => pageEl.appendChild(h));
        return [];
      }
      return moved;
    }

    let currentPage = createPage();
    let maxH = currentPage.clientHeight;
    let availW = getPageAvailWidth(currentPage);
    let rowPx = parseFloat(window.getComputedStyle(currentPage).lineHeight) || 22.75;

    function startNewPage(carriedHeadings) {
      currentPage = createPage();
      maxH = currentPage.clientHeight;
      availW = getPageAvailWidth(currentPage);
      rowPx = parseFloat(window.getComputedStyle(currentPage).lineHeight) || 22.75;
      (carriedHeadings || []).forEach(h => {
        currentPage.appendChild(h);
        autoFitElement(h, availW);
        snapToGrid(h, rowPx);
      });
    }

    for (let i = 0; i < rawChildren.length; i++) {
      const el = rawChildren[i];
      if (el.classList && el.classList.contains('page-break')) {
        if (currentPage.children.length > 0) {
          startNewPage();
        }
        continue;
      }
      currentPage.appendChild(el);
      autoFitElement(el, availW);
      snapToGrid(el, rowPx);

      if ((el.tagName === 'UL' || el.tagName === 'OL') && currentPage.children.length > 1 && overflowsPage(currentPage, el, maxH)) {
        const items = Array.from(el.children);
        const overflowItems = [];
        while (items.length > 0 && overflowsPage(currentPage, el, maxH)) {
          overflowItems.unshift(items.pop());
          el.removeChild(overflowItems[0]);
        }
        if (el.children.length === 0) {
          currentPage.removeChild(el);
          overflowItems.forEach(li => el.appendChild(li));
          const carried = pullTrailingHeadings(currentPage);
          startNewPage(carried);
          currentPage.appendChild(el);
          autoFitElement(el, availW);
          snapToGrid(el, rowPx);
        } else if (overflowItems.length > 0) {
          snapToGrid(el, rowPx);
          const contList = document.createElement(el.tagName.toLowerCase());
          if (el.tagName === 'OL') {
            const startAttr = parseInt(el.getAttribute('start') || '1', 10);
            contList.setAttribute('start', String(startAttr + el.children.length));
          }
          overflowItems.forEach(li => contList.appendChild(li));
          rawChildren.splice(i + 1, 0, contList);
          startNewPage();
        }
        continue;
      }

      if (isHeadingEl(el) && currentPage.children.length > 1) {
        const pRect = currentPage.getBoundingClientRect();
        const pPadB = parseFloat(window.getComputedStyle(currentPage).paddingBottom) || 0;
        const eRect = el.getBoundingClientRect();
        if (eRect.bottom > (pRect.bottom - pPadB - rowPx * 3.0)) {
          currentPage.removeChild(el);
          const carried = pullTrailingHeadings(currentPage);
          startNewPage(carried);
          currentPage.appendChild(el);
          autoFitElement(el, availW);
          snapToGrid(el, rowPx);
          continue;
        }
      }

      if (currentPage.children.length > 1 && overflowsPage(currentPage, el, maxH)) {
        currentPage.removeChild(el);
        const carried = pullTrailingHeadings(currentPage);
        startNewPage(carried);
        currentPage.appendChild(el);
        autoFitElement(el, availW);
        snapToGrid(el, rowPx);
      }
    }
  }

  function auditPagesOverflow() {
    const report = [];
    const allPages = document.querySelectorAll('.page');
    allPages.forEach((pg, idx) => {
      const pNum = idx + 1;
      const hasVOverflow = pg.scrollHeight > pg.clientHeight + 4;
      const hasHOverflow = pg.scrollWidth > pg.clientWidth + 4;
      if (hasVOverflow || hasHOverflow) {
        report.push({
          page: pNum,
          verticalOverflowPx: Math.max(0, pg.scrollHeight - pg.clientHeight),
          horizontalOverflowPx: Math.max(0, pg.scrollWidth - pg.clientWidth)
        });
      }
    });
    return report;
  }

  global.NotebookPaginator = {
    layout: runNotebookLayout,
    audit: auditPagesOverflow
  };
})(window);
