(function () {
    'use strict';

    document.querySelectorAll('[data-carousel]').forEach(function (carousel) {
        var rail = carousel.querySelector('.bleed-carousel__track');
        var prev = carousel.querySelector('[data-carousel-prev]');
        var next = carousel.querySelector('[data-carousel-next]');
        if (!rail || !prev || !next) return;

        function step() {
            var slide = rail.querySelector('.bleed-carousel__slide');
            if (!slide) return rail.clientWidth;
            var gap = parseFloat(getComputedStyle(rail).columnGap) || 0;
            return slide.getBoundingClientRect().width + gap;
        }

        function update() {
            var end = rail.scrollWidth - rail.clientWidth;
            prev.disabled = rail.scrollLeft <= 2;
            next.disabled = rail.scrollLeft >= end - 2;
        }

        function move(direction) {
            var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
            rail.scrollBy({ left: direction * step(), behavior: reduced ? 'auto' : 'smooth' });
        }

        prev.addEventListener('click', function () {
            move(-1);
        });
        next.addEventListener('click', function () {
            move(1);
        });
        rail.addEventListener('keydown', function (event) {
            if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
                event.preventDefault();
                move(event.key === 'ArrowLeft' ? -1 : 1);
            }
        });
        rail.addEventListener('scroll', update, { passive: true });
        window.addEventListener('resize', update);
        update();
    });
})();
