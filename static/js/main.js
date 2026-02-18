/**
 * InternATS – Global JavaScript Utilities
 */

document.addEventListener('DOMContentLoaded', function () {

    // ── Auto-dismiss flash messages after 5 seconds ─────────────────
    const flashes = document.querySelectorAll('.flash');
    flashes.forEach(function (flash) {
        setTimeout(function () {
            flash.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
            flash.style.opacity = '0';
            flash.style.transform = 'translateX(20px)';
            setTimeout(function () { flash.remove(); }, 400);
        }, 5000);
    });

    // ── Highlight active nav link ────────────────────────────────────
    const currentPath = window.location.pathname;
    document.querySelectorAll('.nav-link').forEach(function (link) {
        const href = link.getAttribute('href');
        if (href && currentPath.startsWith(href) && href !== '/') {
            link.style.background = 'rgba(99,102,241,0.12)';
            link.style.color = '#818cf8';
        }
    });

    // ── Animate KPI numbers on load ──────────────────────────────────
    document.querySelectorAll('.kpi-data h2').forEach(function (el) {
        const text = el.textContent.trim();
        const num = parseFloat(text.replace(/[^0-9.]/g, ''));
        const suffix = text.replace(/[0-9.]/g, '');
        if (!isNaN(num) && num > 0) {
            let start = 0;
            const duration = 800;
            const step = num / (duration / 16);
            const timer = setInterval(function () {
                start += step;
                if (start >= num) {
                    start = num;
                    clearInterval(timer);
                }
                el.textContent = (Number.isInteger(num) ? Math.round(start) : start.toFixed(1)) + suffix;
            }, 16);
        }
    });

    // ── Animate meter fills ──────────────────────────────────────────
    document.querySelectorAll('.meter-fill, .skill-bar-fill').forEach(function (el) {
        const targetWidth = el.style.width;
        el.style.width = '0%';
        setTimeout(function () {
            el.style.width = targetWidth;
        }, 100);
    });

    // ── Confirm before form submissions with data-confirm ────────────
    document.querySelectorAll('form[data-confirm]').forEach(function (form) {
        form.addEventListener('submit', function (e) {
            const msg = form.getAttribute('data-confirm');
            if (!confirm(msg)) {
                e.preventDefault();
            }
        });
    });

    // ── Table row click to navigate (if data-href set on tr) ─────────
    document.querySelectorAll('tr[data-href]').forEach(function (row) {
        row.style.cursor = 'pointer';
        row.addEventListener('click', function () {
            window.location.href = row.getAttribute('data-href');
        });
    });

    // ── Smooth scroll for anchor links ───────────────────────────────
    document.querySelectorAll('a[href^="#"]').forEach(function (anchor) {
        anchor.addEventListener('click', function (e) {
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                e.preventDefault();
                target.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        });
    });

});
