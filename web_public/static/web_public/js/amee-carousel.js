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
            // Filet de sécurité: l'évènement de défilement n'arrive pas toujours pendant un défilement lissé
            setTimeout(update, 120);
            setTimeout(update, 500);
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
        // Glisser à la souris (le tactile défile déjà nativement)
        var drag = null;
        rail.addEventListener('pointerdown', function (event) {
            if (event.pointerType !== 'mouse' || event.button !== 0) return;
            drag = { x: event.clientX, left: rail.scrollLeft, moved: false };
        });
        window.addEventListener('pointermove', function (event) {
            if (!drag) return;
            var dx = event.clientX - drag.x;
            if (!drag.moved && Math.abs(dx) > 5) {
                drag.moved = true;
                rail.classList.add('is-dragging');
            }
            if (drag.moved) rail.scrollLeft = drag.left - dx;
        });
        function stopDrag() {
            if (!drag) return;
            var moved = drag.moved;
            drag = null;
            if (moved) {
                // Retire le mode glisser au tour suivant, après le clic éventuel qui suit le relâchement
                setTimeout(function () { rail.classList.remove('is-dragging'); }, 0);
            }
        }
        window.addEventListener('pointerup', stopDrag);
        window.addEventListener('pointercancel', stopDrag);
        rail.addEventListener('scroll', update, { passive: true });
        rail.addEventListener('scrollend', update);
        window.addEventListener('resize', update);
        update();
    });
})();
