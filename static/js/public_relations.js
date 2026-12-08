document.addEventListener('DOMContentLoaded', () => {
    const categoryTabs = Array.from(
        document.querySelectorAll('[data-pr-category]')
    );
    const yearFilters = Array.from(
        document.querySelectorAll('[data-pr-year]')
    );
    const cards = Array.from(document.querySelectorAll('[data-pr-card]'));
    const selectedTitle = document.getElementById('pr-selected-title');
    const selectedMeta = document.getElementById('pr-selected-meta');
    const selectedCover = document.getElementById('pr-selected-cover-image');
    const selectedAction = document.getElementById('pr-selected-action');
    const selectedActionLabel = document.getElementById(
        'pr-selected-action-label'
    );
    const selectedDetails = document.getElementById('pr-selected-details');
    const selectedEmpty = document.getElementById('pr-selected-empty');
    const noResults = document.getElementById('pr-no-results');

    if (!categoryTabs.length || !cards.length || !selectedTitle) {
        return;
    }

    let activeCategory = categoryTabs[0].dataset.prCategory;
    let activeYear = 'all';
    let selectedCard = null;

    const updateAction = (card) => {
        if (!selectedAction) {
            return;
        }

        const url = card.dataset.url;
        const external = card.dataset.external === 'true';
        selectedAction.hidden = !url;
        if (!url) {
            selectedAction.removeAttribute('href');
            selectedAction.removeAttribute('target');
            selectedAction.removeAttribute('rel');
            return;
        }

        selectedAction.href = url;
        if (external) {
            selectedAction.target = '_blank';
            selectedAction.rel = 'noopener noreferrer';
        } else {
            selectedAction.removeAttribute('target');
            selectedAction.removeAttribute('rel');
        }

        selectedAction.querySelector('i').className = (
            external
                ? 'fa-solid fa-arrow-up-right-from-square'
                : 'fa-solid fa-download'
        );
        selectedActionLabel.textContent = (
            external ? 'Open document' : 'Download document'
        );
    };

    const selectDocument = (card) => {
        selectedCard = card;
        selectedDetails.hidden = false;
        selectedEmpty.hidden = true;
        cards.forEach((candidate) => {
            const button = candidate.querySelector('[data-pr-select]');
            button.setAttribute('aria-pressed', String(candidate === card));
        });

        selectedTitle.textContent = card.dataset.title;
        selectedMeta.textContent = (
            `${card.dataset.categoryName} · ${card.dataset.year}`
        );
        selectedCover.src = card.querySelector('[data-pr-select] img').src;
        selectedCover.alt = `${card.dataset.title} cover`;
        updateAction(card);
    };

    const filterCards = () => {
        const [yearStart, yearEnd] = activeYear === 'all'
            ? []
            : activeYear.split(':').map(Number);

        const visibleCards = cards.filter((card) => {
            const categoryMatches = card.dataset.category === activeCategory;
            const year = Number(card.dataset.year);
            const yearMatches = activeYear === 'all'
                || (year >= yearStart && year <= yearEnd);
            const visible = categoryMatches && yearMatches;
            card.hidden = !visible;
            return visible;
        });

        if (noResults) {
            noResults.hidden = visibleCards.length > 0;
        }

        if (
            visibleCards.length
            && (!selectedCard || !visibleCards.includes(selectedCard))
        ) {
            selectDocument(visibleCards[0]);
        } else if (!visibleCards.length) {
            selectedCard = null;
            selectedDetails.hidden = true;
            selectedEmpty.hidden = false;
        }
    };

    categoryTabs.forEach((tab) => {
        tab.addEventListener('click', () => {
            activeCategory = tab.dataset.prCategory;
            activeYear = 'all';
            categoryTabs.forEach((candidate) => {
                const active = candidate === tab;
                candidate.classList.toggle('is-active', active);
                candidate.setAttribute('aria-selected', String(active));
            });
            yearFilters.forEach((filter) => {
                const active = filter.dataset.prYear === 'all';
                filter.classList.toggle('is-active', active);
                filter.setAttribute('aria-pressed', String(active));
            });
            filterCards();
        });
    });

    yearFilters.forEach((filter) => {
        filter.addEventListener('click', () => {
            activeYear = filter.dataset.prYear;
            yearFilters.forEach((candidate) => {
                const active = candidate === filter;
                candidate.classList.toggle('is-active', active);
                candidate.setAttribute('aria-pressed', String(active));
            });
            filterCards();
        });
    });

    document.addEventListener('click', (event) => {
        const selectButton = event.target.closest('[data-pr-select]');
        if (selectButton) {
            const card = selectButton.closest('[data-pr-card]');
            if (card && !card.hidden) {
                selectDocument(card);
            }
        }
    });

    filterCards();
});
