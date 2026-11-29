(() => {
    const bar = document.querySelector('.footer-newsletter-mobile');
    const dismissButton = bar?.querySelector('.footer-newsletter-dismiss');
    if (!bar || !dismissButton) return;

    const storageKey = 'bnc_newsletter_bar_dismissed_until';
    const dismissalPeriod = 30 * 24 * 60 * 60 * 1000;

    try {
        const dismissedUntil = Number(window.localStorage.getItem(storageKey) || 0);
        if (dismissedUntil > Date.now()) {
            bar.hidden = true;
        } else if (dismissedUntil) {
            window.localStorage.removeItem(storageKey);
        }
    } catch (error) {
        // The close button still hides the bar for the current page if storage is unavailable.
    }

    dismissButton.addEventListener('click', () => {
        bar.hidden = true;
        try {
            window.localStorage.setItem(storageKey, String(Date.now() + dismissalPeriod));
        } catch (error) {
            // The bar remains hidden until the page is reloaded.
        }
    });
})();
