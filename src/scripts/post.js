/* ==========================================================================
   PAshKite의 잡동사니 — Single Post & Reader Utilities
   Reading progress, Auto TOC, Code Copy, Lightbox, Share Modal, RSS Copy, Keyboard a11y
   ========================================================================== */
(function (global) {
  'use strict';

  function notify(msg) {
    if (global.PKTheme && typeof global.PKTheme.showToast === 'function') {
      global.PKTheme.showToast(msg);
    }
  }

  function fallbackCopyText(text) {
    return new Promise(function (resolve, reject) {
      var ta = null;
      try {
        ta = document.createElement('textarea');
        ta.value = text;
        ta.setAttribute('readonly', '');
        ta.style.position = 'fixed';
        ta.style.top = '-9999px';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        var ok = document.execCommand('copy');
        if (ok === false) {
          reject(new Error('execCommand copy failed'));
        } else {
          resolve();
        }
      } catch (e) {
        reject(e);
      } finally {
        if (ta && ta.parentNode) {
          ta.parentNode.removeChild(ta);
        }
      }
    });
  }

  function copyText(text) {
    if (global.navigator && global.navigator.clipboard && typeof global.navigator.clipboard.writeText === 'function') {
      return global.navigator.clipboard.writeText(text).catch(function () {
        return fallbackCopyText(text);
      });
    }
    return fallbackCopyText(text);
  }

  function initReadingProgress() {
    var container = document.getElementById('readingProgress');
    if (!container) {
      return;
    }
    function updateProgress() {
      var docHeight = document.documentElement.scrollHeight - global.innerHeight;
      var ratio = docHeight > 0 ? Math.min(Math.max(global.scrollY / docHeight, 0), 1) : 0;
      container.style.transform = 'scaleX(' + ratio.toFixed(4) + ')';
      container.setAttribute('aria-valuenow', String(Math.round(ratio * 100)));
    }
    global.addEventListener('scroll', updateProgress, { passive: true });
    global.addEventListener('resize', updateProgress, { passive: true });
    updateProgress();
  }

  function initAutoToc() {
    var toc = document.getElementById('postToc');
    var body = document.querySelector('.post-body');
    if (!toc || !body) {
      return;
    }
    var headings = body.querySelectorAll('h2, h3');
    if (headings.length === 0) {
      toc.hidden = true;
      return;
    }
    var list = toc.querySelector('.toc-list');
    if (!list) {
      var title = document.createElement('h2');
      title.className = 'post-toc-title';
      title.textContent = '목차';
      list = document.createElement('ol');
      list.className = 'toc-list';
      toc.textContent = '';
      toc.appendChild(title);
      toc.appendChild(list);
    } else {
      list.textContent = '';
    }

    var usedIds = Object.create(null);
    var validHeadings = [];
    var linkById = Object.create(null);
    var seq = 1;

    function hasOtherElementWithId(targetId, selfEl) {
      if (!targetId) {
        return false;
      }
      var first = document.getElementById(targetId);
      if (first && first !== selfEl) {
        return true;
      }
      var nodes = document.querySelectorAll('[id]');
      for (var idx = 0; idx < nodes.length; idx++) {
        if (nodes[idx] !== selfEl && nodes[idx].id === targetId) {
          return true;
        }
      }
      return false;
    }

    for (var i = 0; i < headings.length; i++) {
      var h = headings[i];
      var text = (h.textContent || '').trim();
      if (!text) {
        continue;
      }
      var id = h.id ? h.id.trim() : '';
      if (!id || usedIds[id] || hasOtherElementWithId(id, h)) {
        var candidate = 'sec-' + seq;
        seq += 1;
        while (usedIds[candidate] || hasOtherElementWithId(candidate, h)) {
          candidate = 'sec-' + seq;
          seq += 1;
        }
        id = candidate;
        h.id = id;
      }
      usedIds[id] = true;
      validHeadings.push(h);

      var li = document.createElement('li');
      li.className = h.tagName.toLowerCase() === 'h3' ? 'toc-subitem' : 'toc-item';
      var a = document.createElement('a');
      a.href = '#' + id;
      a.textContent = text;
      (function (targetHeading, targetId) {
        a.addEventListener('click', function (e) {
          e.preventDefault();
          var prefersReduced = Boolean(
            global.matchMedia && global.matchMedia('(prefers-reduced-motion: reduce)').matches
          );
          targetHeading.scrollIntoView({
            behavior: prefersReduced ? 'auto' : 'smooth',
            block: 'start'
          });
          try {
            global.history.replaceState(null, '', '#' + targetId);
          } catch (err) {
            // Ignore history state errors
          }
          setActiveTocLink(targetId);
        });
      })(h, id);
      li.appendChild(a);
      list.appendChild(li);
      linkById[id] = a;
    }

    if (validHeadings.length === 0) {
      toc.hidden = true;
      return;
    }

    var activeId = '';
    function setActiveTocLink(id) {
      if (!id || id === activeId) {
        return;
      }
      if (activeId && linkById[activeId]) {
        linkById[activeId].classList.remove('is-active');
        linkById[activeId].removeAttribute('aria-current');
      }
      activeId = id;
      if (linkById[activeId]) {
        linkById[activeId].classList.add('is-active');
        linkById[activeId].setAttribute('aria-current', 'location');
      }
    }

    setActiveTocLink(validHeadings[0].id);

    if (typeof global.IntersectionObserver === 'function') {
      var observer = new global.IntersectionObserver(function (entries) {
        for (var m = 0; m < entries.length; m++) {
          if (entries[m].isIntersecting) {
            setActiveTocLink(entries[m].target.id);
            break;
          }
        }
      }, { rootMargin: '-10% 0px -75% 0px', threshold: 0 });
      for (var k = 0; k < validHeadings.length; k++) {
        observer.observe(validHeadings[k]);
      }
    } else {
      global.addEventListener('scroll', function () {
        var current = validHeadings[0].id;
        for (var n = 0; n < validHeadings.length; n++) {
          if (validHeadings[n].getBoundingClientRect().top <= 120) {
            current = validHeadings[n].id;
          }
        }
        setActiveTocLink(current);
      }, { passive: true });
    }
  }

  function initCodeCopy() {
    var blocks = document.querySelectorAll('.post-body pre');
    for (var i = 0; i < blocks.length; i++) {
      (function (pre) {
        if (pre.querySelector('.code-copy-btn')) {
          return;
        }
        var btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'code-copy-btn';
        btn.textContent = '복사';
        btn.setAttribute('aria-label', '코드 복사');
        btn.addEventListener('click', function () {
          var codeEl = pre.querySelector('code');
          var text = '';
          if (codeEl) {
            text = codeEl.textContent || '';
          } else {
            var clone = pre.cloneNode(true);
            var copyBtns = clone.querySelectorAll('.code-copy-btn');
            for (var c = 0; c < copyBtns.length; c++) {
              if (copyBtns[c].parentNode) {
                copyBtns[c].parentNode.removeChild(copyBtns[c]);
              }
            }
            text = clone.textContent || '';
          }
          copyText(text).then(function () {
            btn.textContent = '복사됨';
            notify('코드를 클립보드에 복사했습니다.');
            clearTimeout(btn._pkCopyTimer);
            btn._pkCopyTimer = setTimeout(function () {
              btn.textContent = '복사';
            }, 1800);
          }).catch(function () {
            notify('코드 복사에 실패했습니다.');
          });
        });
        pre.appendChild(btn);
      })(blocks[i]);
    }
  }

  function initImageFadeIn() {
    var images = document.querySelectorAll('.post-body img');
    for (var i = 0; i < images.length; i++) {
      (function (img) {
        if (img.complete) {
          img.style.opacity = '1';
        } else {
          var reveal = function () {
            img.style.opacity = '1';
          };
          img.addEventListener('load', reveal, { once: true });
          img.addEventListener('error', reveal, { once: true });
        }
      })(images[i]);
    }
  }

  function initLightbox() {
    var lightbox = document.getElementById('lightbox');
    if (!lightbox) {
      return;
    }
    var lbImg = lightbox.querySelector('.lightbox-img');
    var lbCaption = lightbox.querySelector('.lightbox-caption');
    var closeBtn = lightbox.querySelector('.lightbox-close');
    var backdrop = lightbox.querySelector('.lightbox-backdrop');
    var lastFocused = null;

    function closeLightbox() {
      lightbox.hidden = true;
      document.body.style.overflow = '';
      if (lastFocused && typeof lastFocused.focus === 'function') {
        lastFocused.focus();
      }
      lastFocused = null;
    }

    function openLightbox(src, alt, triggerEl) {
      lastFocused = triggerEl || document.activeElement;
      if (lbImg) {
        lbImg.src = src;
        lbImg.alt = alt || '';
      }
      if (lbCaption) {
        lbCaption.textContent = alt || '';
      }
      lightbox.hidden = false;
      document.body.style.overflow = 'hidden';
      if (closeBtn) {
        closeBtn.focus();
      }
    }

    var images = document.querySelectorAll('.post-body img');
    for (var i = 0; i < images.length; i++) {
      (function (img) {
        if (!img.hasAttribute('tabindex')) {
          img.tabIndex = 0;
        }
        if (!img.hasAttribute('role')) {
          img.setAttribute('role', 'button');
        }
        function triggerOpen() {
          var lbAttr = (img.getAttribute('data-lightbox-src') || '').trim();
          var rawSrcAttr = (img.getAttribute('src') || '').trim();
          var hasSrcset = Boolean((img.getAttribute('srcset') || '').trim());
          var src = lbAttr || ((rawSrcAttr || hasSrcset) ? (img.currentSrc || img.src) : '');
          if (src) {
            openLightbox(src, img.alt || '', img);
          }
        }
        img.addEventListener('click', triggerOpen);
        img.addEventListener('keydown', function (e) {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            triggerOpen();
          }
        });
      })(images[i]);
    }

    if (closeBtn) {
      closeBtn.addEventListener('click', closeLightbox);
    }
    if (backdrop) {
      backdrop.addEventListener('click', closeLightbox);
    }
    lightbox.addEventListener('click', function (e) {
      if (e.target === lightbox) {
        closeLightbox();
      }
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !lightbox.hidden) {
        closeLightbox();
      }
    });
  }

  function initShareModal() {
    var modal = document.getElementById('shareModal');
    if (!modal) {
      return;
    }
    var urlInput = document.getElementById('shareUrlInput');
    var openButtons = document.querySelectorAll('[data-share-open]');
    var closeButtons = modal.querySelectorAll('[data-share-close], [data-share-backdrop], .modal-backdrop');
    var copyBtn = modal.querySelector('[data-copy-share]');
    var primaryCloseBtn = modal.querySelector('[data-share-close]');
    var lastFocused = null;

    function openModal(e) {
      lastFocused = (e && e.currentTarget) ? e.currentTarget : document.activeElement;
      if (urlInput) {
        urlInput.value = global.location ? global.location.href : 'https://pashkite.blogspot.com/';
      }
      modal.hidden = false;
      document.body.style.overflow = 'hidden';
      var focusTarget = copyBtn || primaryCloseBtn;
      if (focusTarget && typeof focusTarget.focus === 'function') {
        focusTarget.focus();
      }
    }

    function closeModal() {
      modal.hidden = true;
      document.body.style.overflow = '';
      if (lastFocused && typeof lastFocused.focus === 'function') {
        lastFocused.focus();
      }
      lastFocused = null;
    }

    for (var i = 0; i < openButtons.length; i++) {
      openButtons[i].addEventListener('click', openModal);
    }
    for (var j = 0; j < closeButtons.length; j++) {
      closeButtons[j].addEventListener('click', closeModal);
    }
    modal.addEventListener('click', function (e) {
      if (e.target === modal) {
        closeModal();
      }
    });
    if (copyBtn && urlInput) {
      copyBtn.addEventListener('click', function () {
        copyText(urlInput.value).then(function () {
          notify('링크를 클립보드에 복사했습니다.');
        }).catch(function () {
          notify('링크 복사에 실패했습니다.');
        });
      });
    }
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !modal.hidden) {
        closeModal();
      }
    });
  }

  function initRssCopy() {
    var buttons = document.querySelectorAll('[data-rss-copy], [data-copy-rss]');
    for (var i = 0; i < buttons.length; i++) {
      buttons[i].addEventListener('click', function () {
        var targetSelector = this.getAttribute('data-copy-target') || '#rssFeedUrl';
        var input = document.querySelector(targetSelector);
        var value = input ? input.value : 'https://pashkite.blogspot.com/feeds/posts/default?alt=rss';
        var btn = this;
        var origLabel = btn.getAttribute('data-orig-label');
        if (!origLabel) {
          origLabel = (btn.textContent || '').trim() || '주소 복사';
          btn.setAttribute('data-orig-label', origLabel);
        }
        copyText(value).then(function () {
          btn.textContent = '복사됨';
          notify('RSS 주소를 복사했습니다.');
          clearTimeout(btn._pkRssTimer);
          btn._pkRssTimer = setTimeout(function () {
            btn.textContent = origLabel;
          }, 1800);
        }).catch(function () {
          notify('RSS 주소 복사에 실패했습니다.');
        });
      });
    }
  }

  function initKeyboardCards() {
    var selector = '[data-href], [data-card-href], .post-card[tabindex="0"], .study-card[tabindex="0"], .category-card[tabindex="0"], .featured-card[tabindex="0"], [role="link"][tabindex="0"]';
    var cards = document.querySelectorAll(selector);
    var interactiveTags = { A: true, BUTTON: true, INPUT: true, TEXTAREA: true, SELECT: true };
    for (var i = 0; i < cards.length; i++) {
      cards[i].addEventListener('keydown', function (e) {
        if (e.key !== 'Enter' && e.key !== ' ') {
          return;
        }
        var targetTag = (e.target && e.target.tagName) ? e.target.tagName.toUpperCase() : '';
        if (interactiveTags[targetTag]) {
          return;
        }
        var href = this.getAttribute('data-href') || this.getAttribute('data-card-href');
        if (!href) {
          var anchor = this.querySelector('a[href]');
          href = anchor ? anchor.getAttribute('href') : '';
        }
        if (href) {
          e.preventDefault();
          global.location.href = href;
        }
      });
    }
  }

  function getSafePostUrl(rawUrl) {
    if (!rawUrl || typeof rawUrl !== 'string') {
      return null;
    }
    var cleaned = String(rawUrl).replace(/[\u0000-\u001f\u007f\ufffd]+/g, '').trim();
    if (!cleaned || /^(\/\/|\/\\|\\)/.test(cleaned)) {
      return null;
    }
    try {
      var base = (global.location && global.location.origin && global.location.origin !== 'null')
        ? global.location.origin
        : 'https://pashkite.blogspot.com';
      var parsed = new URL(cleaned, base);
      var proto = parsed.protocol.toLowerCase();
      if (proto === 'http:' || proto === 'https:') {
        return parsed.href;
      }
    } catch (e) {
      return null;
    }
    return null;
  }

  function initReadingTimeEstimate() {
    var el = document.getElementById('readingTimeEstimate');
    if (!el || (el.textContent || '').trim() !== '') {
      return;
    }
    var body = document.querySelector('.post-body');
    if (!body) {
      return;
    }
    var rawText = (body.textContent || '').trim();
    if (!rawText) {
      return;
    }
    var cjkMatches = rawText.match(/[\u1100-\u11FF\u3040-\u30FF\u3130-\u318F\u3400-\u4DBF\u4E00-\u9FFF\uAC00-\uD7A3]/g);
    var cjkCount = cjkMatches ? cjkMatches.length : 0;
    var nonCjk = rawText.replace(/[\u1100-\u11FF\u3040-\u30FF\u3130-\u318F\u3400-\u4DBF\u4E00-\u9FFF\uAC00-\uD7A3]/g, ' ').trim();
    var wordCount = nonCjk ? nonCjk.split(/\s+/).filter(Boolean).length : 0;
    var minutes = Math.max(1, Math.round((cjkCount / 450) + (wordCount / 200)));
    el.textContent = minutes + '분 읽기';
  }

  function initRelatedPosts() {
    var container = document.getElementById('relatedPosts');
    if (!container || container.children.length > 0) {
      return;
    }
    if (!global.PKTheme || typeof global.PKTheme.fetchAllFeedPosts !== 'function') {
      return;
    }

    var article = document.querySelector('.post-article');
    var currentId = article ? (article.getAttribute('data-post-id') || '').trim() : '';
    var currentPath = (global.location && global.location.pathname)
      ? global.location.pathname.replace(/\/+$/, '').toLowerCase()
      : '';

    var currentLabels = Object.create(null);
    var currentRoots = Object.create(null);
    var parseLabel = typeof global.PKTheme.parseHierarchicalLabel === 'function'
      ? global.PKTheme.parseHierarchicalLabel
      : function (lbl) {
          var s = String(lbl || '').trim();
          return { full: s, segments: s ? [s] : [], leaf: s, parent: '' };
        };

    var pillEls = document.querySelectorAll('.post-article .tag-pill');
    for (var p = 0; p < pillEls.length; p++) {
      var lbl = (pillEls[p].getAttribute('data-full-label') || pillEls[p].textContent || '').trim();
      if (!lbl) {
        continue;
      }
      currentLabels[lbl.toLowerCase()] = true;
      var parsedCurr = parseLabel(lbl);
      if (parsedCurr.segments && parsedCurr.segments.length > 0) {
        currentRoots[parsedCurr.segments[0].toLowerCase()] = true;
      }
    }

    global.PKTheme.fetchAllFeedPosts().then(function (posts) {
      if (!posts || posts.length === 0) {
        container.hidden = true;
        return;
      }

      var candidates = [];
      for (var i = 0; i < posts.length; i++) {
        var post = posts[i];
        if (!post) {
          continue;
        }
        var safeHref = getSafePostUrl(post.url);
        if (!safeHref) {
          continue;
        }

        var postId = String(post.id || '').trim();
        if (currentId && (
          postId === currentId ||
          (postId.length > currentId.length && (
            postId.slice(-(currentId.length + 1)) === ('-' + currentId) ||
            postId.slice(-(currentId.length + 1)) === ('.' + currentId)
          ))
        )) {
          continue;
        }
        if (currentPath) {
          try {
            var postPath = new URL(safeHref).pathname.replace(/\/+$/, '').toLowerCase();
            if (postPath && postPath === currentPath) {
              continue;
            }
          } catch (e) {
            // ignore URL pathname comparison error
          }
        }

        var score = 0;
        var postLabels = Array.isArray(post.labels) ? post.labels : [];
        for (var l = 0; l < postLabels.length; l++) {
          var pl = String(postLabels[l] || '').trim();
          if (!pl) {
            continue;
          }
          if (currentLabels[pl.toLowerCase()]) {
            score += 3;
          }
          var parsedPost = parseLabel(pl);
          if (parsedPost.segments && parsedPost.segments.length > 0 && currentRoots[parsedPost.segments[0].toLowerCase()]) {
            score += 1;
          }
        }

        candidates.push({
          post: post,
          safeHref: safeHref,
          score: score,
          index: i
        });
      }

      if (candidates.length === 0) {
        container.hidden = true;
        return;
      }

      candidates.sort(function (a, b) {
        if (b.score !== a.score) {
          return b.score - a.score;
        }
        return a.index - b.index;
      });

      var top = candidates.slice(0, 3);
      var head = document.createElement('div');
      head.className = 'section-head';
      var heading = document.createElement('h2');
      heading.className = 'section-title';
      heading.textContent = '관련 글';
      head.appendChild(heading);

      var grid = document.createElement('div');
      grid.className = 'related-grid';

      var interactiveTags = { A: true, BUTTON: true, INPUT: true, TEXTAREA: true, SELECT: true };

      for (var t = 0; t < top.length; t++) {
        var entry = top[t];
        var item = entry.post;
        var card = document.createElement('article');
        card.className = 'post-card';
        card.setAttribute('tabindex', '0');
        card.setAttribute('data-card-href', entry.safeHref);

        var thumbUrl = getSafePostUrl(item.thumbnail);
        if (thumbUrl) {
          var thumbLink = document.createElement('a');
          thumbLink.className = 'card-thumb';
          thumbLink.setAttribute('href', entry.safeHref);
          var thumbImg = document.createElement('img');
          thumbImg.setAttribute('src', thumbUrl);
          thumbImg.setAttribute('alt', item.title || '');
          thumbImg.setAttribute('loading', 'lazy');
          thumbLink.appendChild(thumbImg);
          card.appendChild(thumbLink);
        }

        var bodyDiv = document.createElement('div');
        bodyDiv.className = 'card-body';

        var labels = Array.isArray(item.labels) ? item.labels : [];
        if (labels.length > 0) {
          var tagList = document.createElement('div');
          tagList.className = 'tag-list';
          tagList.setAttribute('aria-label', '태그');
          var visibleTags = labels.slice(0, 2);
          for (var v = 0; v < visibleTags.length; v++) {
            var fullTag = String(visibleTags[v] || '').trim();
            if (!fullTag) {
              continue;
            }
            var parsedTag = parseLabel(fullTag);
            var pill = document.createElement('span');
            pill.className = 'tag-pill';
            pill.setAttribute('data-full-label', fullTag);
            pill.setAttribute('title', fullTag);
            pill.textContent = parsedTag.leaf || fullTag;
            tagList.appendChild(pill);
          }
          if (labels.length > 2) {
            var overflow = document.createElement('span');
            overflow.className = 'tag-overflow';
            overflow.textContent = '+' + (labels.length - 2);
            tagList.appendChild(overflow);
          }
          bodyDiv.appendChild(tagList);
        }

        var titleH3 = document.createElement('h3');
        titleH3.className = 'card-title';
        var titleA = document.createElement('a');
        titleA.setAttribute('href', entry.safeHref);
        titleA.textContent = item.title || '제목 없음';
        titleH3.appendChild(titleA);
        bodyDiv.appendChild(titleH3);

        if (item.summary) {
          var excerpt = document.createElement('p');
          excerpt.className = 'card-excerpt';
          var summaryText = String(item.summary).trim();
          excerpt.textContent = summaryText.length > 110 ? (summaryText.slice(0, 110) + '…') : summaryText;
          bodyDiv.appendChild(excerpt);
        }

        if (item.published) {
          var metaDiv = document.createElement('div');
          metaDiv.className = 'card-meta';
          var timeEl = document.createElement('time');
          var dateStr = String(item.published).slice(0, 10);
          timeEl.setAttribute('datetime', dateStr);
          timeEl.textContent = dateStr;
          metaDiv.appendChild(timeEl);
          bodyDiv.appendChild(metaDiv);
        }

        card.appendChild(bodyDiv);

        card.addEventListener('keydown', function (e) {
          if (e.key !== 'Enter' && e.key !== ' ') {
            return;
          }
          var targetTag = (e.target && e.target.tagName) ? e.target.tagName.toUpperCase() : '';
          if (interactiveTags[targetTag]) {
            return;
          }
          var href = this.getAttribute('data-card-href');
          if (href) {
            e.preventDefault();
            global.location.href = href;
          }
        });

        grid.appendChild(card);
      }

      container.appendChild(head);
      container.appendChild(grid);
    }).catch(function () {
      container.hidden = true;
    });
  }

  function initPostUtils() {
    initReadingProgress();
    initAutoToc();
    initCodeCopy();
    initImageFadeIn();
    initLightbox();
    initShareModal();
    initRssCopy();
    initKeyboardCards();
    initReadingTimeEstimate();
    initRelatedPosts();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initPostUtils);
  } else {
    initPostUtils();
  }
})(window);
