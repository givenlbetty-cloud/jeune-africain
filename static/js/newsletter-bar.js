(() => {
    const dismissalPeriod = 30 * 24 * 60 * 60 * 1000;

    function bindDismissible(root, dismissButton, storageKey) {
        if (!root || !dismissButton) return;

        try {
            const dismissedUntil = Number(window.localStorage.getItem(storageKey) || 0);
            if (dismissedUntil > Date.now()) {
                root.hidden = true;
            } else if (dismissedUntil) {
                window.localStorage.removeItem(storageKey);
            }
        } catch (error) {
            // The close button still hides the element for the current page if storage is unavailable.
        }

        dismissButton.addEventListener('click', () => {
            root.hidden = true;
            try {
                window.localStorage.setItem(storageKey, String(Date.now() + dismissalPeriod));
            } catch (error) {
                // The element remains hidden until the page is reloaded.
            }
        });
    }

    const mobileBar = document.querySelector('.footer-newsletter-mobile');
    bindDismissible(
        mobileBar,
        mobileBar?.querySelector('.footer-newsletter-dismiss'),
        'bnc_newsletter_bar_dismissed_until'
    );

    document.querySelectorAll('[data-newsletter-dismissible]').forEach((block) => {
        bindDismissible(
            block,
            block.querySelector('.newsletter-block-dismiss'),
            'bnc_newsletter_block_dismissed_until'
        );
    });
})();
