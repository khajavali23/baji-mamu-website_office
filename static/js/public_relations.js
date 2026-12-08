/*
 * Public Relations reports archive.
 * The page is rendered from the database; this script only shows and hides
 * the report tiles the server rendered, by category and five-year range.
 * The current view is kept in the address (?category=&year=) so a refresh
 * keeps it. The "Annual Report" block switches between its English and
 * Arabic versions; it is not affected by the category and year filters.
 */
document.addEventListener('DOMContentLoaded', () => {
    const root = document.querySelector('[data-pr-archive]');
    if (!root) {
        return;
    }

    // "Annual Report <year>" block: switch heading and image between the
    // English and Arabic versions stored in the database.
    const feature = root.querySelector('[data-pr-feature]');
    if (feature) {
        const languageTabs = [...feature.querySelectorAll('[data-pr-feature-language]')];
        const heading = feature.querySelector('#pr-feature-title span');
        const image = feature.querySelector('#pr-feature-image');
        const missing = feature.querySelector('#pr-feature-missing');
        const pdf = feature.querySelector('#pr-feature-pdf');
        const pdfOpen = feature.querySelector('#pr-feature-pdf-open');
        const pdfDownload = feature.querySelector('#pr-feature-pdf-download');
        languageTabs.forEach((tab) => tab.addEventListener('click', () => {
            languageTabs.forEach((other) => {
                const on = other === tab;
                other.classList.toggle('is-active', on);
                other.setAttribute('aria-selected', String(on));
            });
            heading.textContent = tab.dataset.heading;
            image.hidden = !tab.dataset.image;
            missing.hidden = Boolean(tab.dataset.image);
            if (tab.dataset.image) {
                image.src = tab.dataset.image;
                image.alt = tab.dataset.heading;
            } else {
                image.removeAttribute('src');
            }
            // Only the selected language's PDF is offered; no PDF, no links.
            if (pdf) {
                const hasPdf = Boolean(tab.dataset.pdfOpen);
                pdf.hidden = !hasPdf;
                pdfOpen.href = hasPdf ? tab.dataset.pdfOpen : '#';
                pdfDownload.href = hasPdf ? tab.dataset.pdfDownload : '#';
            }
        }));
    }

    const tabs = [...root.querySelectorAll('[data-pr-category]')];
    const yearButtons = [...root.querySelectorAll('[data-pr-year]')];
    const cards = [...root.querySelectorAll('[data-pr-card]')];
    const noResults = document.getElementById('pr-no-results');
    if (!tabs.length) {
        return;
    }

    const state = {
        category: (tabs.find((t) => t.classList.contains('is-active')) || tabs[0]).dataset.prCategory,
        year: (yearButtons.find((b) => b.classList.contains('is-active')) || { dataset: { prYear: 'all' } }).dataset.prYear,
    };
    const yearButton = (key) => yearButtons.find((b) => b.dataset.prYear === key);

    const inYear = (card) => {
        if (state.year === 'all') {
            return true;
        }
        const button = yearButton(state.year);
        const year = Number(card.dataset.year);
        return Boolean(button) && year >= Number(button.dataset.start) && year <= Number(button.dataset.end);
    };

    const apply = () => {
        tabs.forEach((tab) => {
            const on = tab.dataset.prCategory === state.category;
            tab.classList.toggle('is-active', on);
            tab.setAttribute('aria-selected', String(on));
        });

        // Only offer the ranges that contain reports in this category.
        yearButtons.forEach((button) => {
            if (button.dataset.prYear !== 'all') {
                button.hidden = !button.dataset.categories.includes(` ${state.category} `);
            }
        });
        const current = yearButton(state.year);
        if (!current || current.hidden) {
            state.year = 'all';
        }
        yearButtons.forEach((button) => {
            const on = button.dataset.prYear === state.year;
            button.classList.toggle('is-active', on);
            button.setAttribute('aria-pressed', String(on));
        });

        let shown = 0;
        cards.forEach((card) => {
            const show = card.dataset.category === state.category && inYear(card);
            card.hidden = !show;
            shown += show ? 1 : 0;
        });
        noResults.hidden = shown > 0;
        noResults.querySelector('p').textContent = state.year === 'all'
            ? 'No reports have been published in this category yet.'
            : 'No reports in this category for the selected years.';

        const next = new URLSearchParams({ category: state.category });
        if (state.year !== 'all') {
            next.set('year', state.year);
        }
        window.history.replaceState(null, '', `${window.location.pathname}?${next}`);
    };

    tabs.forEach((tab) => tab.addEventListener('click', () => {
        state.category = tab.dataset.prCategory;
        apply();
    }));

    yearButtons.forEach((button) => button.addEventListener('click', () => {
        state.year = button.dataset.prYear;
        apply();
    }));

    // Arrow keys move between category tabs, as expected for a tab list.
    root.querySelector('.pr-category-tabs').addEventListener('keydown', (event) => {
        if (event.key !== 'ArrowRight' && event.key !== 'ArrowLeft') {
            return;
        }
        const index = tabs.indexOf(document.activeElement);
        if (index < 0) {
            return;
        }
        const next = tabs[(index + (event.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length];
        next.focus();
        next.click();
    });

    apply();
});
