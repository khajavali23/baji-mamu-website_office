/*
 * Global dashboard search: dropdown of live results under the topbar field.
 *
 * Presentation only. It does not add a backend: while the administrator
 * types, it loads the existing search page (GET {% url 'search' %}?q=...)
 * in the background and reads the result rows that page already renders
 * (main.workspace a.result -> <span>type</span><strong>title</strong>).
 * Every link opens the same destination, in the same tab or a new tab,
 * as on the full results page. Pressing Enter without choosing a result
 * still submits the form normally.
 */
(() => {
    const form = document.querySelector('[data-global-search]');
    const input = form && form.querySelector('input[name="q"]');
    const pop = form && form.querySelector('#searchPop');

    if (!form || !input || !pop || !window.fetch || !window.DOMParser) {
        return;
    }

    const MIN_CHARS = 2;
    const PER_GROUP = 5;
    const DELAY = 180;

    // Types the existing search view returns, in the order shown.
    const GROUPS = {
        Navigation: { label: 'Menu items', icon: 'fa-solid fa-sitemap' },
        Page: { label: 'Pages', icon: 'fa-regular fa-file-lines' },
        Document: { label: 'Documents', icon: 'fa-regular fa-file-pdf' },
        News: { label: 'News', icon: 'fa-regular fa-newspaper' },
    };
    const ORDER = Object.keys(GROUPS);

    const cache = new Map();
    let timer = 0;
    let controller = null;
    let lastQuery = null;
    let active = -1;

    const esc = (text) => String(text).replace(/[&<>"']/g, (c) => ({
        '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
    }[c]));

    const highlight = (text, q) => {
        const words = q.split(/\s+/).filter(Boolean)
            .map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
        if (!words.length) {
            return esc(text);
        }
        const re = new RegExp('(' + words.join('|') + ')', 'ig');
        return String(text).split(re)
            .map((part, i) => (i % 2 ? '<mark>' + esc(part) + '</mark>' : esc(part)))
            .join('');
    };

    const searchUrl = (q) => {
        const url = new URL(form.action, window.location.href);
        url.searchParams.set('q', q);
        return url;
    };

    const fileName = (href) => {
        try {
            return decodeURIComponent(href.split('?')[0].split('/').pop() || '');
        } catch (e) {
            return href.split('/').pop() || '';
        }
    };

    const hostOf = (href) => {
        try {
            return new URL(href, window.location.href).host;
        } catch (e) {
            return '';
        }
    };

    // Second line for a result, built only from what the result row holds.
    const contextFor = (r) => {
        if (r.type === 'Navigation') {
            return 'Menu item on the website';
        }
        if (r.type === 'Page') {
            return 'Content page on the website';
        }
        if (r.type === 'Document') {
            return fileName(r.href) || 'Document file';
        }
        if (r.type === 'News') {
            return r.href && r.href !== '#' ? 'Link: ' + hostOf(r.href) : 'No link set';
        }
        return '';
    };

    const parseResults = (html) => {
        const doc = new DOMParser().parseFromString(html, 'text/html');
        return [...doc.querySelectorAll('main.workspace a.result')].map((a) => ({
            type: (a.querySelector('span')?.textContent || '').trim(),
            title: (a.querySelector('strong')?.textContent || '').trim(),
            href: a.getAttribute('href') || '#',
            newTab: a.getAttribute('target') === '_blank',
        }));
    };

    const options = () => [...pop.querySelectorAll('[role="option"]')];

    const setActive = (index) => {
        const list = options();
        list.forEach((el) => el.classList.remove('is-active'));
        active = list.length ? (index + list.length) % list.length : -1;
        if (active >= 0) {
            const el = list[active];
            el.classList.add('is-active');
            el.scrollIntoView({ block: 'nearest' });
            input.setAttribute('aria-activedescendant', el.id);
        } else {
            input.removeAttribute('aria-activedescendant');
        }
    };

    const open = () => {
        pop.hidden = false;
        form.classList.add('is-open');
        input.setAttribute('aria-expanded', 'true');
    };

    const close = () => {
        pop.hidden = true;
        form.classList.remove('is-open');
        input.setAttribute('aria-expanded', 'false');
        input.removeAttribute('aria-activedescendant');
        active = -1;
    };

    const render = (html) => {
        pop.innerHTML = html;
        active = -1;
        input.removeAttribute('aria-activedescendant');
        open();
    };

    const footer = (q, label) => (
        '<a class="sp-all" role="option" id="sp-opt-all" href="' + esc(searchUrl(q).href) + '">'
        + '<span>' + label + '</span>'
        + '<span class="sp-keys"><kbd>Enter</kbd></span>'
        + '</a>'
    );

    const renderHint = () => {
        render(
            '<div class="sp-head"><strong>Search the website content</strong></div>'
            + '<p class="sp-intro">Finds names of these items, and opens them as visitors see them:</p>'
            + '<ul class="sp-scope">'
            + ORDER.map((t) => '<li><i class="' + GROUPS[t].icon + '" aria-hidden="true"></i>' + GROUPS[t].label + '</li>').join('')
            + '</ul>'
            + '<div class="sp-tips"><span><kbd>/</kbd> focus search</span>'
            + '<span><kbd>↑</kbd><kbd>↓</kbd> move</span>'
            + '<span><kbd>Enter</kbd> open</span>'
            + '<span><kbd>Esc</kbd> close</span></div>'
        );
    };

    const renderLoading = (q) => {
        render(
            '<div class="sp-head"><strong>Searching for “' + esc(q) + '”</strong></div>'
            + '<div class="sp-loading" aria-live="polite">'
            + '<span class="sp-spin" aria-hidden="true"></span>Looking through menu items, pages, documents and news…'
            + '</div>'
        );
    };

    const renderError = (q) => {
        render(
            '<div class="sp-empty"><i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>'
            + '<strong>Results could not be loaded here</strong>'
            + '<p>Open the full search page instead.</p></div>'
            + footer(q, 'Open search results for “' + esc(q) + '”')
        );
    };

    const renderResults = (q, results) => {
        if (!results.length) {
            render(
                '<div class="sp-empty"><i class="fa-regular fa-folder-open" aria-hidden="true"></i>'
                + '<strong>No matches for “' + esc(q) + '”</strong>'
                + '<p>Try a shorter word, or part of a name, e.g. “policy” or “report”.</p></div>'
            );
            return;
        }

        const groups = new Map();
        results.forEach((r) => {
            if (!groups.has(r.type)) {
                groups.set(r.type, []);
            }
            groups.get(r.type).push(r);
        });
        const types = [...groups.keys()].sort((a, b) => {
            const ia = ORDER.indexOf(a);
            const ib = ORDER.indexOf(b);
            return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
        });

        let n = 0;
        let html = '<div class="sp-head"><strong>Results for “' + esc(q) + '”</strong>'
            + '<span>' + results.length + ' match' + (results.length === 1 ? '' : 'es') + '</span></div>'
            + '<div class="sp-body">';

        types.forEach((type) => {
            const meta = GROUPS[type] || { label: type, icon: 'fa-regular fa-circle-dot' };
            const items = groups.get(type);
            const gid = 'sp-g-' + type.toLowerCase().replace(/[^a-z0-9]+/g, '-');
            html += '<div class="sp-group" role="group" aria-labelledby="' + gid + '">'
                + '<div class="sp-label" id="' + gid + '">' + esc(meta.label)
                + '<span>' + items.length + '</span></div>';
            items.slice(0, PER_GROUP).forEach((r) => {
                html += '<a class="sp-item" role="option" id="sp-opt-' + (n += 1) + '" href="' + esc(r.href) + '"'
                    + (r.newTab ? ' target="_blank" rel="noopener"' : '') + '>'
                    + '<span class="sp-icon t-' + esc(type.toLowerCase()) + '"><i class="' + meta.icon + '" aria-hidden="true"></i></span>'
                    + '<span class="sp-text"><strong>' + highlight(r.title, q) + '</strong>'
                    + '<small>' + esc(contextFor(r)) + '</small></span>'
                    + (r.newTab
                        ? '<i class="fa-solid fa-arrow-up-right-from-square sp-go" title="Opens in a new tab" aria-label="Opens in a new tab"></i>'
                        : '<i class="fa-solid fa-arrow-right sp-go" aria-hidden="true"></i>')
                    + '</a>';
            });
            if (items.length > PER_GROUP) {
                html += '<div class="sp-more">+ ' + (items.length - PER_GROUP) + ' more in full results</div>';
            }
            html += '</div>';
        });

        html += '</div>' + footer(q, 'View all ' + results.length + ' result' + (results.length === 1 ? '' : 's') + ' for “' + esc(q) + '”');
        render(html);
    };

    const run = () => {
        const q = input.value.trim();

        if (q === lastQuery && !pop.hidden) {
            return;
        }
        lastQuery = q;

        if (controller) {
            controller.abort();
            controller = null;
        }

        if (q.length < MIN_CHARS) {
            renderHint();
            return;
        }

        if (cache.has(q)) {
            renderResults(q, cache.get(q));
            return;
        }

        renderLoading(q);
        controller = new AbortController();
        const mine = controller;
        const url = searchUrl(q);

        fetch(url.href, { credentials: 'same-origin', signal: mine.signal, headers: { Accept: 'text/html' } })
            .then((res) => {
                // A redirect elsewhere (e.g. to the login page) is not a results page.
                if (!res.ok || new URL(res.url).pathname !== url.pathname) {
                    throw new Error('unexpected response');
                }
                return res.text();
            })
            .then((html) => {
                const results = parseResults(html);
                cache.set(q, results);
                if (input.value.trim() === q) {
                    renderResults(q, results);
                }
            })
            .catch((err) => {
                if (err.name !== 'AbortError' && input.value.trim() === q) {
                    lastQuery = null;
                    renderError(q);
                }
            });
    };

    input.addEventListener('focus', () => {
        lastQuery = null;
        run();
    });

    input.addEventListener('input', () => {
        clearTimeout(timer);
        timer = setTimeout(run, DELAY);
    });

    input.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
            if (pop.hidden) {
                lastQuery = null;
                run();
                return;
            }
            e.preventDefault();
            setActive(active + (e.key === 'ArrowDown' ? 1 : -1));
        } else if (e.key === 'Enter' && active >= 0 && !pop.hidden) {
            // Open the highlighted result; otherwise Enter submits the form as before.
            e.preventDefault();
            options()[active]?.click();
        } else if (e.key === 'Escape') {
            if (!pop.hidden) {
                e.preventDefault();
                close();
            } else {
                input.blur();
            }
        }
    });

    pop.addEventListener('mousemove', (e) => {
        const el = e.target.closest('[role="option"]');
        if (el) {
            const index = options().indexOf(el);
            if (index !== active) {
                setActive(index);
            }
        }
    });

    // Keep focus in the field when a result is pressed, so the click lands.
    pop.addEventListener('mousedown', (e) => {
        if (e.target.closest('[role="option"]')) {
            e.preventDefault();
        }
    });

    pop.addEventListener('click', (e) => {
        if (e.target.closest('[role="option"]')) {
            setTimeout(close, 0);
        }
    });

    document.addEventListener('mousedown', (e) => {
        if (!form.contains(e.target)) {
            close();
        }
    });

    form.addEventListener('focusout', (e) => {
        if (!form.contains(e.relatedTarget)) {
            close();
        }
    });

    // "/" focuses the search from anywhere, unless the user is typing.
    document.addEventListener('keydown', (e) => {
        if (e.key !== '/' || e.ctrlKey || e.metaKey || e.altKey) {
            return;
        }
        const t = e.target;
        if (t.closest && t.closest('input, textarea, select, [contenteditable=""], [contenteditable="true"]')) {
            return;
        }
        if (input.offsetParent === null) {
            return;
        }
        e.preventDefault();
        input.focus();
        input.select();
    });
})();
