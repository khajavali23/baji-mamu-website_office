(()=>{const side=document.getElementById('side');document.getElementById('mobileSide')?.addEventListener('click',()=>side.classList.toggle('open'));document.getElementById('collapse')?.addEventListener('click',()=>side.classList.toggle('collapsed'));const c=document.getElementById('createBtn');c?.addEventListener('click',e=>{e.stopPropagation();c.parentElement.classList.toggle('open')});document.addEventListener('click',()=>c?.parentElement.classList.remove('open'));const type=document.querySelector('[name="button_type"]');if(type){const fields={url:'url',page:'page',document:'document',image:'image',email:'email'};const sync=()=>Object.entries(fields).forEach(([k,n])=>{const el=document.querySelector('[name="'+n+'"]')?.closest('label');if(el)el.style.display=k===type.value?'block':'none'});type.addEventListener('change',sync);sync()}})();

(() => {
    const input = document.querySelector('[data-section-image-input]');
    const preview = input
        ? document.getElementById(input.dataset.previewTarget || 'section-image-preview')
        : null;
    const label = input
        ? document.getElementById(input.dataset.previewLabel || 'section-image-preview-label')
        : null;
    const clearInput = document.querySelector(
        `input[name="${input?.name}-clear"]`
    );
    const currentLabel = input?.dataset.currentLabel || 'Current section image';
    const emptyLabel = input?.dataset.emptyLabel || 'No section image uploaded.';
    let previewUrl = '';

    if (!input || !preview || !label) {
        return;
    }

    const showOriginalPreview = () => {
        if (previewUrl) {
            URL.revokeObjectURL(previewUrl);
            previewUrl = '';
        }

        if (preview.dataset.originalSrc) {
            preview.src = preview.dataset.originalSrc;
            preview.hidden = false;
            label.textContent = currentLabel;
        } else {
            preview.removeAttribute('src');
            preview.hidden = true;
            label.textContent = emptyLabel;
        }
    };

    input.addEventListener('change', () => {
        const file = input.files && input.files[0];
        if (!file) {
            showOriginalPreview();
            return;
        }

        if (clearInput) {
            clearInput.checked = false;
        }

        if (file.type.startsWith('image/')) {
            if (previewUrl) {
                URL.revokeObjectURL(previewUrl);
            }
            previewUrl = URL.createObjectURL(file);
            preview.src = previewUrl;
            preview.hidden = false;
            preview.alt = `Preview of ${file.name}`;
            label.textContent = 'Selected image preview';
        }
    });

    clearInput?.addEventListener('change', () => {
        if (clearInput.checked) {
            input.value = '';
            if (previewUrl) {
                URL.revokeObjectURL(previewUrl);
                previewUrl = '';
            }
            preview.removeAttribute('src');
            preview.hidden = true;
            label.textContent = `The ${currentLabel.replace('Current ', '').toLowerCase()} will be removed when saved.`;
        } else {
            showOriginalPreview();
        }
    });
})();
