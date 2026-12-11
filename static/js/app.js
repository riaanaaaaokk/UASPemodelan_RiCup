/* RiCup — skrip antarmuka.
   Dimuat sekali dan di-cache antar halaman; perilaku sama seperti sebelumnya. */
(function () {
  'use strict';
/* ---- halaman ---- */
document.querySelectorAll('form').forEach(function (f) {
      f.addEventListener('submit', function (e) {
        if (e.defaultPrevented) return;
        var b = e.submitter || f.querySelector('button[type="submit"], button:not([type])');
        if (!b || f.dataset.sent) return;
        f.dataset.sent = '1';
        /* Tombol yang dinonaktifkan tidak ikut terkirim. Salin name/value tombol
           penekan ke input tersembunyi agar aksi seperti "Sahkan pembayaran"
           tetap sampai ke server. */
        if (b.name) {
          var mirror = document.createElement('input');
          mirror.type = 'hidden';
          mirror.name = b.name;
          mirror.value = b.value;
          f.appendChild(mirror);
        }
        b.disabled = true;
        b.dataset.label = b.textContent;
        b.textContent = (window.RICUP_I18N && window.RICUP_I18N.processing) || 'Memproses...';
      });
    });

    (function () {
      var sidebar = document.getElementById('app-sidebar');
      var toggle = document.getElementById('sidebar-toggle');
      var overlay = document.getElementById('sidebar-overlay');
      if (!sidebar || !toggle || !overlay) return;

      function setSidebarOpen(open) {
        sidebar.classList.toggle('is-open', open);
        overlay.hidden = !open;
        toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
        document.body.classList.toggle('nav-open', open);
        if (window.matchMedia('(max-width: 760px)').matches) {
          if (open) {
            var firstLink = sidebar.querySelector('.sidebar-nav a[href]');
            if (firstLink) firstLink.focus();
          } else {
            toggle.focus();
          }
        }
      }

      toggle.addEventListener('click', function () {
        setSidebarOpen(!sidebar.classList.contains('is-open'));
      });
      overlay.addEventListener('click', function () { setSidebarOpen(false); });
      window.addEventListener('resize', function () {
        if (!window.matchMedia('(max-width: 760px)').matches) setSidebarOpen(false);
      });
      sidebar.querySelectorAll('a').forEach(function (link) {
        link.addEventListener('click', function () {
          if (window.matchMedia('(max-width: 760px)').matches) setSidebarOpen(false);
        });
      });
      document.addEventListener('keydown', function (event) {
        if (event.key === 'Escape' && sidebar.classList.contains('is-open')) setSidebarOpen(false);
        if (event.key !== 'Tab' || !sidebar.classList.contains('is-open') ||
            !window.matchMedia('(max-width: 760px)').matches) return;
        var focusable = Array.prototype.filter.call(sidebar.querySelectorAll('a[href], summary'), function (item) {
          return item.getClientRects().length > 0;
        });
        if (!focusable.length) return;
        var first = focusable[0];
        var last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      });
    })();

/* ---- Popover lonceng notifikasi: tutup saat klik di luar atau tekan Escape. ---- */
// Popover lonceng notifikasi: tutup saat klik di luar atau tekan Escape.
    (function () {
      var menus = document.querySelectorAll('details.notification-menu');
      if (!menus.length) return;

      function close(menu) {
        menu.open = false;
        var summary = menu.querySelector('summary');
        if (summary) summary.focus();
      }

      document.addEventListener('click', function (event) {
        Array.prototype.forEach.call(menus, function (menu) {
          if (menu.open && !menu.contains(event.target)) menu.open = false;
        });
      });

      document.addEventListener('keydown', function (event) {
        if (event.key !== 'Escape') return;
        Array.prototype.forEach.call(menus, function (menu) {
          if (menu.open) close(menu);
        });
      });
    })();

/* ---- Beranda: progres kegiatan, grid kegiatan, filter chip, salin tautan ---- */
    (function () {
      var list = document.querySelector('[data-journey-list]');
      var jtoggle = document.querySelector('[data-journey-toggle]');
      if (list && jtoggle) {
        var limit = parseInt(list.getAttribute('data-limit') || '3', 10);
        var entries = Array.prototype.slice.call(list.querySelectorAll('[data-journey-item]'));
        if (entries.length > limit) {
          list.classList.add('is-clipped');
          entries.forEach(function (item, i) { if (i >= limit) item.hidden = true; });
          jtoggle.hidden = false;
          jtoggle.setAttribute('aria-expanded', 'false');
          jtoggle.addEventListener('click', function () {
            var clipped = list.classList.toggle('is-clipped');
            entries.forEach(function (item, i) { if (i >= limit) item.hidden = clipped; });
            jtoggle.textContent = clipped
              ? jtoggle.getAttribute('data-label-more')
              : jtoggle.getAttribute('data-label-less');
            jtoggle.setAttribute('aria-expanded', clipped ? 'false' : 'true');
          });
        }
      }

      document.querySelectorAll('[data-collapse-grid]').forEach(function (grid) {
        var rows = parseInt(grid.getAttribute('data-rows') || '3', 10);
        var perRow = parseInt(grid.getAttribute('data-per-row') || '3', 10);
        var wrap = grid.parentNode.querySelector('[data-grid-toggle]');
        var items = Array.prototype.slice.call(grid.children);
        if (items.length <= rows * perRow || !wrap) return;
        grid.classList.add('is-clipped');
        wrap.hidden = false;
        wrap.addEventListener('click', function () {
          var expanded = grid.classList.toggle('is-clipped') === false;
          wrap.textContent = expanded
            ? wrap.getAttribute('data-label-less')
            : wrap.getAttribute('data-label-more');
          wrap.setAttribute('aria-expanded', expanded ? 'true' : 'false');
        });
      });

      var tabs = document.querySelectorAll('.filter-tab');
      var cards = document.querySelectorAll('#upcoming-grid .event-card-wrap');
      var empty = document.getElementById('filter-empty');
      tabs.forEach(function (tab) {
        tab.addEventListener('click', function () {
          var f = tab.dataset.filter;
          tabs.forEach(function (t) { t.setAttribute('aria-pressed', t === tab ? 'true' : 'false'); });
          var shown = 0;
          cards.forEach(function (c) {
            var ok = f === 'semua' || (f === 'gratis' && c.dataset.berbayar === '0') ||
                     (f === 'berbayar' && c.dataset.berbayar === '1') || (f === 'belum' && c.dataset.terdaftar !== '1');
            c.hidden = !ok;
            if (ok) shown++;
          });
          if (empty) empty.hidden = shown > 0;
        });
      });

      document.querySelectorAll('.copy-btn').forEach(function (btn) {
        btn.addEventListener('click', function () {
          var status = btn.parentNode.querySelector('.copy-status');
          var text = btn.dataset.copy;
          if (navigator.clipboard) {
            navigator.clipboard.writeText(text).then(
              function () { status.textContent = window.RICUP_I18N.copied; },
              function () { status.textContent = window.RICUP_I18N.copyFailed; }
            );
          } else {
            status.textContent = window.RICUP_I18N.copyUnsupported;
          }
        });
      });
    })();

/* ---- Antrean admin: tab status, pratinjau baris, dan detail per baris ---- */
    (function () {
      var sections = document.querySelectorAll('[data-queue]');
      if (!sections.length) return;

      Array.prototype.forEach.call(sections, function (section) {
        var tabs = Array.prototype.slice.call(section.querySelectorAll('[data-status-filter]'));
        var list = section.querySelector('[data-collapse-list]');
        if (!tabs.length || !list) return;

        var rows = Array.prototype.slice.call(list.querySelectorAll('tr[data-status]'));
        var toggle = section.querySelector('[data-collapse-toggle]');
        var empty = section.querySelector('[data-filter-empty]');
        var preview = parseInt(list.getAttribute('data-preview') || '0', 10) || rows.length;
        var filter = 'all';
        var expanded = false;

        function render() {
          var shown = 0;
          rows.forEach(function (row, index) {
            var match = filter === 'all' || row.getAttribute('data-status') === filter;
            var visible = match && (filter !== 'all' || expanded || index < preview);
            row.hidden = !visible;
            if (visible) shown += 1;
          });
          if (empty) empty.hidden = shown > 0;
          if (toggle) {
            toggle.hidden = !(filter === 'all' && rows.length > preview);
            toggle.textContent = expanded
              ? toggle.getAttribute('data-label-less')
              : toggle.getAttribute('data-label-more');
            toggle.setAttribute('aria-expanded', expanded ? 'true' : 'false');
          }
        }

        tabs.forEach(function (tab) {
          tab.addEventListener('click', function () {
            filter = tab.getAttribute('data-status-filter') || 'all';
            tabs.forEach(function (other) {
              other.setAttribute('aria-pressed', other === tab ? 'true' : 'false');
            });
            render();
          });
        });

        if (toggle) {
          toggle.addEventListener('click', function () {
            expanded = !expanded;
            render();
          });
        }

        var menus = Array.prototype.slice.call(section.querySelectorAll('details.row-menu'));
        menus.forEach(function (menu) {
          menu.addEventListener('toggle', function () {
            if (!menu.open) return;
            menus.forEach(function (other) { if (other !== menu) other.open = false; });
          });
        });

        render();
      });
    })();

/* ---- Daftar admin (pembayaran & kehadiran): saringan tingkat kegiatan
   (semua / masih ada antrean / selesai). Kegiatan berantrean langsung dibuka
   agar admin tidak perlu klik dua kali. ---- */
    (function () {
      var boards = document.querySelectorAll('[data-filter-board]');
      if (!boards.length) return;

      Array.prototype.forEach.call(boards, function (board) {
        var tabs = Array.prototype.slice.call(board.querySelectorAll('[data-board-filter]'));
        var items = Array.prototype.slice.call(board.querySelectorAll('[data-board-state]'));
        var empty = board.querySelector('[data-board-empty]');
        if (!tabs.length || !items.length) return;

        function render() {
          var active = tabs.filter(function (tab) {
            return tab.getAttribute('aria-pressed') === 'true';
          })[0] || tabs[0];
          var filter = active.getAttribute('data-board-filter') || 'all';
          var shown = 0;
          var visibleDetails = [];

          items.forEach(function (item) {
            var visible = filter === 'all' || item.getAttribute('data-board-state') === filter;
            item.hidden = !visible;
            if (!visible) return;
            shown += 1;
            if (item.tagName === 'DETAILS') visibleDetails.push(item);
            if (filter === 'queue' && item.tagName === 'DETAILS') item.open = true;
          });

          /* Halaman tidak boleh tampil kosong: buka kegiatan teratas bila belum ada yang terbuka. */
          if (visibleDetails.length && !visibleDetails.some(function (item) { return item.open; })) {
            visibleDetails[0].open = true;
          }

          if (empty) {
            empty.hidden = items.length === 0 || shown > 0;
            if (!empty.hidden) empty.textContent = active.getAttribute('data-empty') || '';
          }
        }

        tabs.forEach(function (tab) {
          tab.addEventListener('click', function () {
            tabs.forEach(function (other) {
              other.setAttribute('aria-pressed', other === tab ? 'true' : 'false');
            });
            render();
          });
        });

        render();
      });
    })();

/* ---- Beranda publik: reveal dua arah — muncul saat masuk viewport, memudar saat
   keluar lagi ketika pengguna menggulir ke atas. Observer sengaja tidak pernah
   di-unobserve agar kelas dapat dilepas dan dipasang kembali. ---- */
    (function () {
      var targets = document.querySelectorAll('.scroll-reveal');
      if (!targets.length) return;

      document.documentElement.classList.add('reveal-ready');

      if (!('IntersectionObserver' in window)) {
        Array.prototype.forEach.call(targets, function (el) { el.classList.add('is-visible'); });
        return;
      }

      var observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          entry.target.classList.toggle('is-visible', entry.isIntersecting);
        });
      }, { threshold: 0.12, rootMargin: '0px 0px -6% 0px' });

      Array.prototype.forEach.call(targets, function (el) { observer.observe(el); });
    })();

/* ---- Autentikasi: latar slideshow memudar, dan satu panel info (privasi/bantuan)
   yang dibuka satu per satu. Kartu form bergeser ke kiri saat panel terbuka. ---- */
    (function () {
      var slides = document.querySelectorAll('[data-auth-slide]');
      if (!slides.length) return;

      slides[0].classList.add('is-active');
      if (slides.length > 1 && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
        var urls = [];
        Array.prototype.forEach.call(slides, function (slide) {
          var url = slide.getAttribute('data-auth-slide');
          if (url) urls.push(url);
        });
        var current = 0;
        var warmNext = function () {
          if (!urls.length) return;
          var img = new Image();
          img.src = urls[(current + 1) % urls.length];
        };
        if ('requestIdleCallback' in window) window.requestIdleCallback(warmNext); else setTimeout(warmNext, 1500);
        setInterval(function () {
          slides[current].classList.remove('is-active');
          current = (current + 1) % slides.length;
          slides[current].classList.add('is-active');
          warmNext();
        }, 7200);
      }

      var stage = document.querySelector('.auth-stage');
      var info = document.getElementById('auth-info');
      if (!stage || !info) return;
      var toggles = document.querySelectorAll('[data-info-toggle]');
      var panels = info.querySelectorAll('[data-info-panel]');
      var closeBtn = info.querySelector('[data-info-close]');
      var panelsBox = info.querySelector('.auth-info__panels') || info;
      var panelBody = info.querySelector('.auth-info__body');
      var openKey = null;

      /* Penanda gulir: panel yang isinya lebih panjang dari tingginya memudar di
         tepi bawah, dan pudarnya hilang setelah sampai dasar. */
      function syncScrollCue() {
        if (!panelBody) return;
        var overflowing = panelBody.scrollHeight - panelBody.clientHeight > 2;
        var atEnd = panelBody.scrollTop + panelBody.clientHeight >= panelBody.scrollHeight - 4;
        panelBody.setAttribute('data-overflow', overflowing && !atEnd ? 'true' : 'false');
      }
      if (panelBody) {
        panelBody.addEventListener('scroll', syncScrollCue, { passive: true });
        window.addEventListener('resize', syncScrollCue);
      }

      function renderPanel(key) {
        Array.prototype.forEach.call(panels, function (panel) {
          panel.hidden = panel.getAttribute('data-info-panel') !== key;
        });
        Array.prototype.forEach.call(toggles, function (btn) {
          btn.setAttribute('aria-expanded', btn.getAttribute('data-info-toggle') === key ? 'true' : 'false');
        });
        if (key) {
          stage.setAttribute('data-info', key);
          info.setAttribute('data-open', '');
          panelsBox.setAttribute('role', 'dialog');
          panelsBox.setAttribute('aria-label', info.querySelector('[data-info-panel="' + key + '"] .auth-info__title').textContent.trim());
          if (panelBody) { panelBody.scrollTop = 0; syncScrollCue(); }
        } else {
          stage.removeAttribute('data-info');
          info.removeAttribute('data-open');
          panelsBox.removeAttribute('role');
          panelsBox.removeAttribute('aria-label');
        }
      }

      function closePanel(returnFocus) {
        var last = openKey;
        openKey = null;
        renderPanel(null);
        if (!returnFocus) return;
        Array.prototype.forEach.call(toggles, function (btn) {
          if (btn.getAttribute('data-info-toggle') === last) btn.focus();
        });
      }

      Array.prototype.forEach.call(panels, function (panel) { panel.hidden = true; });
      Array.prototype.forEach.call(toggles, function (btn) {
        btn.addEventListener('click', function () {
          var key = btn.getAttribute('data-info-toggle');
          if (key === openKey) { closePanel(true); return; }
          openKey = key;
          renderPanel(key);
          /* Pindahkan fokus ke tombol tutup panel, lalu kembalikan ke pemicu saat ditutup. */
          if (closeBtn) closeBtn.focus({ preventScroll: true });
        });
      });
      if (closeBtn) closeBtn.addEventListener('click', function () { closePanel(true); });
      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && openKey) closePanel(true);
      });
    })();
})();
