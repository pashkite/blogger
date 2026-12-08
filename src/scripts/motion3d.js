/* ==========================================================================
   PAshKite의 잡동사니 — 3D Motion (Hero Parallax, Card Tilt, Flashcards, Scroll Reveal)
   ========================================================================== */
(function (global) {
  'use strict';

  function clamp(val, min, max) {
    return val < min ? min : (val > max ? max : val);
  }

  function initFlashcards() {
    var cards = document.querySelectorAll('button.flashcard-inner');
    for (var i = 0; i < cards.length; i++) {
      if (!cards[i].hasAttribute('aria-pressed')) {
        cards[i].setAttribute('aria-pressed', cards[i].classList.contains('is-flipped') ? 'true' : 'false');
      }
      cards[i].addEventListener('click', function () {
        var flipped = this.classList.toggle('is-flipped');
        this.setAttribute('aria-pressed', flipped ? 'true' : 'false');
      });
    }
  }

  function initScrollReveal(prefersReducedMotion) {
    var targets = document.querySelectorAll('[data-reveal]');
    if (targets.length === 0) {
      return;
    }
    if (prefersReducedMotion || typeof global.IntersectionObserver !== 'function') {
      for (var i = 0; i < targets.length; i++) {
        targets[i].classList.add('is-revealed');
      }
      return;
    }

    document.documentElement.classList.add('motion-ready');
    var pending = [];
    var scrollRaf = 0;
    var observer = null;

    function cleanup() {
      if (scrollRaf) {
        global.cancelAnimationFrame(scrollRaf);
        scrollRaf = 0;
      }
      global.removeEventListener('scroll', onScroll);
      if (observer) {
        observer.disconnect();
      }
    }

    function markRevealed(el) {
      el.classList.add('is-revealed');
      if (observer) {
        observer.unobserve(el);
      }
      var idx = pending.indexOf(el);
      if (idx !== -1) {
        pending.splice(idx, 1);
      }
      if (pending.length === 0) {
        cleanup();
      }
    }

    function revealVisible() {
      scrollRaf = 0;
      var vh = global.innerHeight || 800;
      for (var k = pending.length - 1; k >= 0; k--) {
        var el = pending[k];
        if (el.getBoundingClientRect().top < vh * 1.05) {
          markRevealed(el);
        }
      }
    }

    function onScroll() {
      if (!scrollRaf && pending.length > 0) {
        scrollRaf = global.requestAnimationFrame(revealVisible);
      }
    }

    observer = new global.IntersectionObserver(function (entries) {
      var vh = global.innerHeight || 800;
      for (var m = 0; m < entries.length; m++) {
        if (entries[m].isIntersecting || entries[m].boundingClientRect.top < vh * 1.05) {
          markRevealed(entries[m].target);
        }
      }
    }, { threshold: 0.01 });

    var initialVh = global.innerHeight || 800;
    for (var j = 0; j < targets.length; j++) {
      var rect = targets[j].getBoundingClientRect();
      if (rect.top < initialVh * 0.95) {
        targets[j].classList.add('is-revealed');
      } else {
        pending.push(targets[j]);
        observer.observe(targets[j]);
      }
    }

    if (pending.length > 0) {
      global.addEventListener('scroll', onScroll, { passive: true });
    } else {
      observer.disconnect();
    }
  }

  function initCardTilt() {
    var cards = document.querySelectorAll('[data-tilt]');
    var maxTilt = 5.5;

    for (var i = 0; i < cards.length; i++) {
      (function (card) {
        var rafId = 0;
        var lastX = 0;
        var lastY = 0;
        var sheen = card.querySelector('.card-sheen');

        function applyTilt() {
          rafId = 0;
          var rect = card.getBoundingClientRect();
          if (!rect.width || !rect.height) {
            return;
          }
          var px = clamp((lastX - rect.left) / rect.width, 0, 1);
          var py = clamp((lastY - rect.top) / rect.height, 0, 1);
          var rx = (0.5 - py) * (maxTilt * 2);
          var ry = (px - 0.5) * (maxTilt * 2);
          card.classList.add('is-tilting');
          card.style.transitionProperty = 'opacity';
          card.style.transform = 'perspective(900px) rotateX(' + rx.toFixed(2) + 'deg) rotateY(' + ry.toFixed(2) + 'deg) translateZ(0)';
          if (sheen) {
            sheen.style.background = 'radial-gradient(circle at ' + (px * 100).toFixed(1) + '% ' + (py * 100).toFixed(1) + '%, var(--sheen-color), transparent 62%)';
          }
        }

        function resetTilt() {
          if (rafId) {
            global.cancelAnimationFrame(rafId);
            rafId = 0;
          }
          card.classList.remove('is-tilting');
          card.style.transitionProperty = '';
          card.style.transform = '';
        }

        card.addEventListener('pointermove', function (e) {
          if (e.pointerType && e.pointerType !== 'mouse') {
            return;
          }
          lastX = e.clientX;
          lastY = e.clientY;
          if (!rafId) {
            rafId = global.requestAnimationFrame(applyTilt);
          }
        });

        card.addEventListener('pointerleave', resetTilt);
        card.addEventListener('pointercancel', resetTilt);
      })(cards[i]);
    }
  }

  function initHeroVisibility(prefersReducedMotion) {
    if (prefersReducedMotion) {
      return;
    }
    var stage = document.querySelector('.hero-stage');
    if (!stage) {
      return;
    }
    var isIntersecting = true;
    function syncPaused() {
      stage.classList.toggle('is-paused', !isIntersecting || Boolean(document.hidden));
    }
    if (typeof global.IntersectionObserver === 'function') {
      var observer = new global.IntersectionObserver(function (entries) {
        for (var i = 0; i < entries.length; i++) {
          isIntersecting = entries[i].isIntersecting;
        }
        syncPaused();
      }, { threshold: 0 });
      observer.observe(stage);
    }
    document.addEventListener('visibilitychange', syncPaused);
    syncPaused();
  }

  function initHeroParallax() {
    var hero = document.querySelector('.hero-section');
    var scene = document.querySelector('.hero-scene');
    if (!hero || !scene) {
      return;
    }
    var rafId = 0;
    var lastX = 0;
    var lastY = 0;
    var isVisible = true;

    if (typeof global.IntersectionObserver === 'function') {
      var stage = document.querySelector('.hero-stage') || hero;
      var visObserver = new global.IntersectionObserver(function (entries) {
        for (var i = 0; i < entries.length; i++) {
          isVisible = entries[i].isIntersecting;
          if (!isVisible && rafId) {
            global.cancelAnimationFrame(rafId);
            rafId = 0;
          }
        }
      }, { threshold: 0 });
      visObserver.observe(stage);
    }

    function applyParallax() {
      rafId = 0;
      if (!isVisible) {
        return;
      }
      var rect = hero.getBoundingClientRect();
      if (!rect.width || !rect.height) {
        return;
      }
      var nx = clamp(((lastX - rect.left) / rect.width) - 0.5, -0.5, 0.5);
      var ny = clamp(((lastY - rect.top) / rect.height) - 0.5, -0.5, 0.5);
      var rx = 4 - (ny * 8);
      var ry = -6 + (nx * 10);
      scene.style.transform = 'rotateX(' + rx.toFixed(2) + 'deg) rotateY(' + ry.toFixed(2) + 'deg)';
    }

    function resetParallax() {
      if (rafId) {
        global.cancelAnimationFrame(rafId);
        rafId = 0;
      }
      scene.style.transform = 'rotateX(4deg) rotateY(-6deg)';
    }

    hero.addEventListener('pointermove', function (e) {
      if (!isVisible || (e.pointerType && e.pointerType !== 'mouse')) {
        return;
      }
      lastX = e.clientX;
      lastY = e.clientY;
      if (!rafId) {
        rafId = global.requestAnimationFrame(applyParallax);
      }
    });

    hero.addEventListener('pointerleave', resetParallax);
    hero.addEventListener('pointercancel', resetParallax);
  }

  function initMotion3D() {
    var prefersReducedMotion = Boolean(
      global.matchMedia && global.matchMedia('(prefers-reduced-motion: reduce)').matches
    );
    var isFinePointer = Boolean(
      global.matchMedia && global.matchMedia('(hover: hover) and (pointer: fine)').matches
    );

    initFlashcards();
    initScrollReveal(prefersReducedMotion);
    initHeroVisibility(prefersReducedMotion);

    if (!prefersReducedMotion && isFinePointer) {
      initCardTilt();
      initHeroParallax();
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initMotion3D);
  } else {
    initMotion3D();
  }
})(window);
