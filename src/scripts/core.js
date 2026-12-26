/* ==========================================================================
   PAshKite의 잡동사니 — Core JS (Theme, Nav, Search, DOMParser Sanitizer, Feed API)
   ========================================================================== */
(function (global) {
  'use strict';

  var THEME_KEY = 'pk-theme';
  var THEME_COLORS = {
    light: '#EAF0FB',
    dark: '#1E2136'
  };

  function createLookup(keys) {
    var map = Object.create(null);
    for (var i = 0; i < keys.length; i++) {
      map[keys[i]] = true;
    }
    return map;
  }

  var ALLOWED_TAGS = createLookup([
    'P', 'BR', 'B', 'STRONG', 'I', 'EM', 'U', 'S',
    'CODE', 'PRE', 'BLOCKQUOTE', 'UL', 'OL', 'LI', 'A', 'SPAN'
  ]);

  var BLOCKED_SUBTREES = createLookup([
    'SCRIPT', 'STYLE', 'IFRAME', 'SVG', 'MATH', 'OBJECT', 'EMBED',
    'APPLET', 'FORM', 'TEMPLATE', 'NOSCRIPT', 'TITLE', 'TEXTAREA',
    'XMP', 'NOEMBED', 'NOFRAMES', 'AUDIO', 'VIDEO', 'CANVAS'
  ]);

  function setTheme(mode) {
    var normalized = mode === 'dark' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', normalized);
    try {
      global.localStorage.setItem(THEME_KEY, normalized);
    } catch (e) {
      // Ignore storage quota or private-mode errors
    }
    var meta = document.getElementById('metaThemeColor');
    if (meta) {
      meta.setAttribute('content', THEME_COLORS[normalized]);
    }
    var buttons = document.querySelectorAll('[data-theme-toggle]');
    for (var i = 0; i < buttons.length; i++) {
      buttons[i].setAttribute('aria-pressed', normalized === 'dark' ? 'true' : 'false');
    }
    return normalized;
  }

  function sanitizeUrl(rawUrl, allowMailto) {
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
      var baseOrigin = new URL(base).origin;
      var parsed = new URL(cleaned, base);
      var proto = parsed.protocol.toLowerCase();
      var mailtoOk = allowMailto !== false;
      if (proto === 'http:' || proto === 'https:' || (mailtoOk && proto === 'mailto:')) {
        var isExternal = (proto === 'http:' || proto === 'https:') &&
          (parsed.origin !== baseOrigin || /^https?:/i.test(cleaned));
        return {
          href: cleaned,
          isExternal: isExternal
        };
      }
    } catch (e) {
      return null;
    }
    return null;
  }

  function sanitizeFeedUrl(rawUrl) {
    var safe = sanitizeUrl(rawUrl, false);
    return safe && safe.href ? safe.href : '#';
  }

  function sanitizeNode(node, outDoc) {
    if (node.nodeType === 3) {
      return outDoc.createTextNode(node.nodeValue || '');
    }
    if (node.nodeType !== 1) {
      return null;
    }
    var tag = node.tagName.toUpperCase();
    if (BLOCKED_SUBTREES[tag]) {
      return null;
    }
    var frag = outDoc.createDocumentFragment();
    if (!ALLOWED_TAGS[tag]) {
      for (var c = 0; c < node.childNodes.length; c++) {
        var childClean = sanitizeNode(node.childNodes[c], outDoc);
        if (childClean) {
          frag.appendChild(childClean);
        }
      }
      return frag;
    }
    var el = outDoc.createElement(tag.toLowerCase());
    if (tag === 'A') {
      var urlResult = sanitizeUrl(node.getAttribute('href'));
      if (urlResult && urlResult.href) {
        el.setAttribute('href', urlResult.href);
        var target = node.getAttribute('target');
        if (target === '_blank' || target === '_self') {
          el.setAttribute('target', target);
        }
        if (urlResult.isExternal) {
          el.setAttribute('rel', 'noopener noreferrer nofollow');
        } else if (target === '_blank') {
          el.setAttribute('rel', 'noopener noreferrer');
        }
      }
      var title = node.getAttribute('title');
      if (title) {
        el.setAttribute('title', title);
      }
    }
    for (var i = 0; i < node.childNodes.length; i++) {
      var sanitizedChild = sanitizeNode(node.childNodes[i], outDoc);
      if (sanitizedChild) {
        el.appendChild(sanitizedChild);
      }
    }
    return el;
  }

  function sanitizeHtml(html) {
    var input = String(html == null ? '' : html);
    if (!input) {
      return '';
    }
    var parser = new DOMParser();
    var parsedDoc = parser.parseFromString(input, 'text/html');
    var container = document.createElement('div');
    var body = parsedDoc.body;
    if (!body) {
      return '';
    }
    for (var i = 0; i < body.childNodes.length; i++) {
      var clean = sanitizeNode(body.childNodes[i], document);
      if (clean) {
        container.appendChild(clean);
      }
    }
    return container.innerHTML;
  }

  function parseHierarchicalLabel(label) {
    var full = String(label == null ? '' : label).trim();
    if (!full) {
      return { full: '', segments: [], leaf: '', parent: '' };
    }
    var rawSegments = full.split('-');
    var segments = [];
    for (var i = 0; i < rawSegments.length; i++) {
      var part = rawSegments[i].trim();
      if (part) {
        segments.push(part);
      }
    }
    var leaf = segments.length > 0 ? segments[segments.length - 1] : '';
    var parent = segments.length > 1 ? segments[segments.length - 2] : '';
    return {
      full: full,
      segments: segments,
      leaf: leaf,
      parent: parent
    };
  }

  function normalizeFeedEntry(entry, fallbackIdx) {
    var id = (entry && entry.id && entry.id.$t) ? String(entry.id.$t) : ('post-' + fallbackIdx);
    var title = (entry && entry.title && entry.title.$t) ? String(entry.title.$t) : '';
    var summary = (entry && entry.summary && entry.summary.$t) ? String(entry.summary.$t) : '';
    var published = (entry && entry.published && entry.published.$t) ? String(entry.published.$t) : '';
    var url = '#';
    if (entry && Array.isArray(entry.link)) {
      for (var i = 0; i < entry.link.length; i++) {
        if (entry.link[i] && entry.link[i].rel === 'alternate' && entry.link[i].href) {
          url = sanitizeFeedUrl(entry.link[i].href);
          break;
        }
      }
    }
    var labels = [];
    if (entry && Array.isArray(entry.category)) {
      for (var j = 0; j < entry.category.length; j++) {
        if (entry.category[j] && entry.category[j].term) {
          labels.push(String(entry.category[j].term));
        }
      }
    }
    var thumbnail = (entry && entry.media$thumbnail && entry.media$thumbnail.url) ? String(entry.media$thumbnail.url) : '';
    return {
      id: id,
      title: title,
      summary: summary,
      published: published,
      url: url,
      labels: labels,
      thumbnail: thumbnail
    };
  }

  function sanitizeCachedPost(item, fallbackIdx) {
    if (!item || typeof item !== 'object') {
      return null;
    }
    var rawLabels = Array.isArray(item.labels) ? item.labels : [];
    var labels = [];
    for (var i = 0; i < rawLabels.length; i++) {
      if (rawLabels[i] != null) {
        labels.push(String(rawLabels[i]));
      }
    }
    return {
      id: item.id != null ? String(item.id) : ('post-' + fallbackIdx),
      title: item.title != null ? String(item.title) : '',
      summary: item.summary != null ? String(item.summary) : '',
      published: item.published != null ? String(item.published) : '',
      url: sanitizeFeedUrl(item.url),
      labels: labels,
      thumbnail: item.thumbnail != null ? String(item.thumbnail) : ''
    };
  }

  function fetchAllFeedPosts(options) {
    var opts = options || {};
    var label = opts.label ? String(opts.label).trim() : '';
    var maxResults = Math.min(Math.max(parseInt(opts.maxResults || 150, 10) || 150, 1), 150);
    var maxPages = Math.max(parseInt(opts.maxPages || 20, 10) || 20, 1);
    var shouldReadCache = opts.useCache !== false && !opts.forceRefresh && !opts.bypassCache;
    var shouldWriteCache = opts.useCache !== false && !opts.bypassCache;
    var cacheTtlMs = typeof opts.cacheTtlMs === 'number' ? opts.cacheTtlMs : 300000;
    var cacheKey = 'pk-feed-cache:' + (label || '__all__');

    var hasExplicitMaxPages = opts.maxPages !== undefined;
    var requestedLimit = hasExplicitMaxPages ? (maxResults * maxPages) : null;

    if (shouldReadCache) {
      try {
        var cachedRaw = global.sessionStorage.getItem(cacheKey);
        if (cachedRaw) {
          var cached = JSON.parse(cachedRaw);
          if (cached && cached.complete !== false && Array.isArray(cached.posts) &&
              typeof cached.ts === 'number' && (Date.now() - cached.ts) < cacheTtlMs) {
            var cleanedPosts = [];
            for (var c = 0; c < cached.posts.length; c++) {
              var safeItem = sanitizeCachedPost(cached.posts[c], c + 1);
              if (safeItem) {
                cleanedPosts.push(safeItem);
              }
            }
            return Promise.resolve(requestedLimit !== null ? cleanedPosts.slice(0, requestedLimit) : cleanedPosts);
          }
        }
      } catch (e) {
        // Ignore storage read errors
      }
    }

    var posts = [];
    var seen = Object.create(null);
    var startIndex = 1;
    var page = 0;
    var isComplete = false;

    function fetchNextPage() {
      if (page >= maxPages) {
        return Promise.resolve();
      }
      page += 1;
      var basePath = label
        ? ('/feeds/posts/summary/-/' + encodeURIComponent(label))
        : '/feeds/posts/summary';
      var url = basePath + '?alt=json&redirect=false&max-results=' + maxResults + '&start-index=' + startIndex;

      return global.fetch(url, { headers: { Accept: 'application/json' } }).then(function (res) {
        if (!res.ok) {
          throw new Error('Feed HTTP error: ' + res.status);
        }
        return res.json();
      }).then(function (data) {
        var feed = data && data.feed ? data.feed : {};
        var entries = Array.isArray(feed.entry) ? feed.entry : [];
        var rawTotal = parseInt((feed.openSearch$totalResults && feed.openSearch$totalResults.$t) || '0', 10);
        var totalResults = (isNaN(rawTotal) || rawTotal < 0) ? 0 : rawTotal;

        var addedThisPage = 0;
        for (var i = 0; i < entries.length; i++) {
          var normalized = normalizeFeedEntry(entries[i], startIndex + i);
          if (!seen[normalized.id]) {
            seen[normalized.id] = true;
            posts.push(normalized);
            addedThisPage += 1;
          }
        }

        if (entries.length === 0 || addedThisPage === 0) {
          isComplete = true;
          return;
        }
        startIndex += entries.length;
        if (totalResults > 0 && startIndex > totalResults) {
          isComplete = true;
          return;
        }
        if (totalResults === 0 && entries.length < maxResults) {
          isComplete = true;
          return;
        }
        return fetchNextPage();
      });
    }

    return fetchNextPage().then(function () {
      if (shouldWriteCache && isComplete) {
        try {
          global.sessionStorage.setItem(cacheKey, JSON.stringify({ ts: Date.now(), complete: true, posts: posts }));
        } catch (e) {
          // Ignore storage write errors
        }
      }
      return posts;
    });
  }

  function showToast(message) {
    var toast = document.getElementById('toastContainer') || document.getElementById('toast');
    if (!toast) {
      return;
    }
    toast.textContent = message;
    toast.classList.add('is-visible');
    clearTimeout(toast._pkTimer);
    toast._pkTimer = setTimeout(function () {
      toast.classList.remove('is-visible');
    }, 2400);
  }

  function syncActiveNavigation() {
    var pageType = document.documentElement.getAttribute('data-page-type') || 'home';
    var pathname = (global.location && global.location.pathname) ? global.location.pathname.toLowerCase() : '';
    var activeKey = 'home';
    if (pageType === 'study' || pathname.indexOf('study') !== -1) {
      activeKey = 'study';
    } else if (pageType === 'page' || pathname.indexOf('/p/') !== -1 || pathname.indexOf('rss') !== -1) {
      activeKey = 'rss';
    } else if (pageType === 'post' || pageType === 'archive' || pageType === 'search') {
      activeKey = 'all';
    }
    var links = document.querySelectorAll('.nav-link[data-nav-key]');
    for (var i = 0; i < links.length; i++) {
      var key = links[i].getAttribute('data-nav-key');
      if (key === activeKey) {
        links[i].classList.add('is-active');
        links[i].setAttribute('aria-current', 'page');
      } else {
        links[i].classList.remove('is-active');
        links[i].removeAttribute('aria-current');
      }
    }
  }

  function buildHighlightedNode(text, query) {
    var frag = document.createDocumentFragment();
    if (!query) {
      frag.appendChild(document.createTextNode(text));
      return frag;
    }
    var lowerText = text.toLowerCase();
    var lowerQuery = query.toLowerCase();
    var pos = 0;
    var idx = lowerText.indexOf(lowerQuery, pos);
    while (idx !== -1) {
      if (idx > pos) {
        frag.appendChild(document.createTextNode(text.slice(pos, idx)));
      }
      var mark = document.createElement('span');
      mark.className = 'title-hl';
      mark.textContent = text.slice(idx, idx + query.length);
      frag.appendChild(mark);
      pos = idx + query.length;
      idx = lowerText.indexOf(lowerQuery, pos);
    }
    if (pos < text.length) {
      frag.appendChild(document.createTextNode(text.slice(pos)));
    }
    return frag;
  }

  function initSearchPopover() {
    var popover = document.getElementById('searchPopover');
    var input = document.getElementById('searchInput');
    var resultsEl = document.getElementById('searchResults');
    var toggles = document.querySelectorAll('[data-search-toggle]');
    if (!popover || !input || !resultsEl) {
      return;
    }

    var cachedPosts = null;
    var isFetching = false;

    function openPopover() {
      popover.hidden = false;
      for (var i = 0; i < toggles.length; i++) {
        toggles[i].setAttribute('aria-expanded', 'true');
      }
      input.focus();
      if (!cachedPosts && !isFetching) {
        isFetching = true;
        fetchAllFeedPosts({ useCache: true }).then(function (posts) {
          isFetching = false;
          cachedPosts = posts;
          if (input.value.trim()) {
            renderResults(input.value.trim());
          }
        }).catch(function () {
          isFetching = false;
          cachedPosts = null;
        });
      }
    }

    function closePopover() {
      popover.hidden = true;
      for (var i = 0; i < toggles.length; i++) {
        toggles[i].setAttribute('aria-expanded', 'false');
      }
    }

    function renderResults(query) {
      resultsEl.textContent = '';
      if (!query) {
        return;
      }
      var list = Array.isArray(cachedPosts) ? cachedPosts : [];
      var qLower = query.toLowerCase();
      var matches = [];
      for (var i = 0; i < list.length; i++) {
        var post = list[i];
        if (!post || typeof post !== 'object') {
          continue;
        }
        var postLabels = Array.isArray(post.labels) ? post.labels.join(' ') : '';
        var hay = (String(post.title || '') + ' ' + String(post.summary || '') + ' ' + postLabels).toLowerCase();
        if (hay.indexOf(qLower) !== -1) {
          matches.push(post);
        }
        if (matches.length >= 6) {
          break;
        }
      }
      if (matches.length === 0) {
        var empty = document.createElement('p');
        empty.className = 'search-result-meta';
        empty.textContent = '검색 결과가 없습니다.';
        resultsEl.appendChild(empty);
        return;
      }
      for (var j = 0; j < matches.length; j++) {
        var item = matches[j];
        var a = document.createElement('a');
        a.className = 'search-result-item';
        a.href = sanitizeFeedUrl(item.url);
        a.setAttribute('role', 'option');

        var titleSpan = document.createElement('span');
        titleSpan.className = 'search-result-title';
        titleSpan.appendChild(buildHighlightedNode(String(item.title || ''), query));

        var metaSpan = document.createElement('span');
        metaSpan.className = 'search-result-meta';
        metaSpan.textContent = item.published ? String(item.published).slice(0, 10) : '';

        a.appendChild(titleSpan);
        a.appendChild(metaSpan);
        resultsEl.appendChild(a);
      }
    }

    for (var i = 0; i < toggles.length; i++) {
      toggles[i].addEventListener('click', function () {
        if (popover.hidden) {
          openPopover();
        } else {
          closePopover();
        }
      });
    }

    input.addEventListener('input', function () {
      renderResults(input.value.trim());
    });

    var quickTags = popover.querySelectorAll('[data-search-term]');
    for (var q = 0; q < quickTags.length; q++) {
      quickTags[q].addEventListener('click', function () {
        var term = this.getAttribute('data-search-term') || '';
        input.value = term;
        renderResults(term);
        input.focus();
      });
    }

    document.addEventListener('keydown', function (e) {
      var activeTag = document.activeElement ? document.activeElement.tagName.toUpperCase() : '';
      var isTyping = activeTag === 'INPUT' || activeTag === 'TEXTAREA' || activeTag === 'SELECT' ||
        Boolean(document.activeElement && document.activeElement.isContentEditable);
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        if (popover.hidden) {
          openPopover();
        } else {
          closePopover();
        }
      } else if (e.key === '/' && !isTyping && popover.hidden) {
        e.preventDefault();
        openPopover();
      } else if (e.key === 'Escape' && !popover.hidden) {
        closePopover();
      }
    });

    document.addEventListener('click', function (e) {
      if (popover.hidden) {
        return;
      }
      var target = e.target;
      if (!popover.contains(target) && !target.closest('[data-search-toggle]')) {
        closePopover();
      }
    });
  }

  function getCardLabelText(card) {
    var parts = [
      card.getAttribute('data-labels') || '',
      card.getAttribute('data-category') || ''
    ];
    var allLabelsEl = card.querySelector('[data-all-labels]');
    if (allLabelsEl) {
      parts.push(allLabelsEl.textContent || '');
    }
    var pills = card.querySelectorAll('.tag-pill');
    for (var p = 0; p < pills.length; p++) {
      parts.push(pills[p].getAttribute('data-full-label') || '');
      parts.push(pills[p].textContent || '');
    }
    return parts.join(' ').toLowerCase();
  }

  function initStudyFilters() {
    var bar = document.querySelector('.study-filter-bar');
    if (!bar) {
      return;
    }
    var buttons = bar.querySelectorAll('[data-study-filter], [data-filter]');
    var cards = document.querySelectorAll('.study-card');
    if (cards.length === 0) {
      cards = document.querySelectorAll('main.main-column .post-card');
    }
    var countEl = document.getElementById('studyResultCount');

    function applyFilter(targetBtn) {
      if (!targetBtn) {
        return;
      }
      var filterVal = (targetBtn.getAttribute('data-study-filter') || targetBtn.getAttribute('data-filter') || 'all').toLowerCase();
      for (var j = 0; j < buttons.length; j++) {
        var active = buttons[j] === targetBtn;
        buttons[j].classList.toggle('is-active', active);
        buttons[j].setAttribute('aria-selected', active ? 'true' : 'false');
      }
      var visibleCount = 0;
      for (var k = 0; k < cards.length; k++) {
        var labels = getCardLabelText(cards[k]);
        var show = filterVal === 'all' || labels.indexOf(filterVal) !== -1;
        cards[k].hidden = !show;
        if (show) {
          visibleCount += 1;
        }
      }
      if (countEl) {
        countEl.textContent = '총 ' + visibleCount + '편의 학습 노트';
      }
    }

    for (var i = 0; i < buttons.length; i++) {
      buttons[i].addEventListener('click', function () {
        applyFilter(this);
      });
    }

    function applyFilterFromHash(resetOnEmpty) {
      var rawHash = (global.location && global.location.hash) ? global.location.hash.replace(/^#/, '') : '';
      if (!rawHash) {
        if (resetOnEmpty) {
          var allBtn = bar.querySelector('[data-study-filter="all"], [data-filter="all"]') || buttons[0];
          if (allBtn) {
            applyFilter(allBtn);
          }
        }
        return;
      }
      try {
        rawHash = decodeURIComponent(rawHash);
      } catch (e) {
        // keep rawHash as-is
      }
      var hashKey = rawHash.trim().toLowerCase();
      if (!hashKey) {
        if (resetOnEmpty) {
          var fallbackBtn = bar.querySelector('[data-study-filter="all"], [data-filter="all"]') || buttons[0];
          if (fallbackBtn) {
            applyFilter(fallbackBtn);
          }
        }
        return;
      }
      var matched = null;
      for (var m = 0; m < buttons.length; m++) {
        if (buttons[m].id && buttons[m].id.toLowerCase() === hashKey) {
          matched = buttons[m];
          break;
        }
      }
      if (!matched) {
        for (var n = 0; n < buttons.length; n++) {
          var val = (buttons[n].getAttribute('data-study-filter') || buttons[n].getAttribute('data-filter') || '').toLowerCase();
          if (val && val === hashKey) {
            matched = buttons[n];
            break;
          }
        }
      }
      if (matched) {
        applyFilter(matched);
      }
    }

    applyFilterFromHash(false);
    global.addEventListener('hashchange', function () {
      applyFilterFromHash(true);
    });
  }

  function initLeafTagLabels() {
    var pills = document.querySelectorAll('.tag-pill[data-full-label]');
    for (var i = 0; i < pills.length; i++) {
      var full = pills[i].getAttribute('data-full-label');
      if (!full) {
        continue;
      }
      var parsed = parseHierarchicalLabel(full);
      if (parsed.leaf && pills[i].textContent.trim() !== parsed.leaf) {
        pills[i].textContent = parsed.leaf;
      }
      if (!pills[i].getAttribute('title')) {
        pills[i].setAttribute('title', full);
      }
    }
  }

  function buildCategoryTreeFromFlatLabels(tree) {
    if (!tree || tree.querySelector('.tree-toggle, .tree-children')) {
      return null;
    }
    var groupMap = Object.create(null);
    var groups = [];
    var orderIndex = 0;
    var items = tree.children;

    for (var i = 0; i < items.length; i++) {
      var li = items[i];
      if (!li || !li.classList || !li.classList.contains('tree-node')) {
        continue;
      }
      var rawName = li.getAttribute('data-label-name');
      if (!rawName) {
        continue;
      }
      var parsed = parseHierarchicalLabel(rawName);
      var segments = parsed.segments || [];
      if (segments.length === 0) {
        continue;
      }
      var linkEl = li.querySelector('a.tree-link');
      var rawHref = linkEl ? linkEl.getAttribute('href') : '';
      var safeHrefObj = rawHref ? sanitizeUrl(rawHref) : null;
      var href = safeHrefObj ? safeHrefObj.href : ('/search/label/' + encodeURIComponent(rawName));
      var count = parseInt(li.getAttribute('data-label-count'), 10);
      if (isNaN(count) || count < 0) {
        count = 0;
      }

      var rootName = segments[0];
      var group = groupMap[rootName];
      if (!group) {
        group = {
          name: rootName,
          href: '',
          directCount: 0,
          childrenCount: 0,
          totalCount: 0,
          order: orderIndex++,
          children: []
        };
        groupMap[rootName] = group;
        groups.push(group);
      }

      if (segments.length === 1) {
        group.href = href;
        group.directCount = count;
      } else {
        group.children.push({
          full: rawName,
          displayLabel: segments.slice(1).join(' · '),
          leaf: parsed.leaf,
          href: href,
          count: count
        });
        group.childrenCount += count;
      }
    }

    if (groups.length === 0) {
      return [];
    }

    for (var g = 0; g < groups.length; g++) {
      var grp = groups[g];
      grp.totalCount = grp.directCount > 0 ? grp.directCount : grp.childrenCount;
      if (!grp.href) {
        grp.href = grp.children.length > 0
          ? grp.children[0].href
          : ('/search/label/' + encodeURIComponent(grp.name));
      }
    }

    groups.sort(function (a, b) {
      if (b.totalCount !== a.totalCount) {
        return b.totalCount - a.totalCount;
      }
      return a.order - b.order;
    });

    var frag = document.createDocumentFragment();
    var firstExpandableDone = false;

    for (var k = 0; k < groups.length; k++) {
      var item = groups[k];
      var hasChildren = item.children.length > 0;
      var expanded = false;
      if (hasChildren && !firstExpandableDone) {
        expanded = true;
        firstExpandableDone = true;
      }

      var nodeLi = document.createElement('li');
      nodeLi.className = expanded ? 'tree-node is-expanded' : 'tree-node';
      if (hasChildren) {
        nodeLi.setAttribute('data-tree-group', item.name);
      }

      var rowDiv = document.createElement('div');
      rowDiv.className = 'tree-row';

      if (hasChildren) {
        var toggleBtn = document.createElement('button');
        toggleBtn.className = 'tree-toggle';
        toggleBtn.type = 'button';
        toggleBtn.setAttribute('aria-expanded', expanded ? 'true' : 'false');
        toggleBtn.setAttribute('aria-label', item.name + ' 하위 카테고리 펼치기');
        toggleBtn.textContent = expanded ? '▾' : '▸';
        rowDiv.appendChild(toggleBtn);
      }

      var groupLink = document.createElement('a');
      groupLink.className = 'tree-link';
      groupLink.setAttribute('href', item.href);
      groupLink.textContent = item.name;
      rowDiv.appendChild(groupLink);

      var badge = document.createElement('span');
      badge.className = 'count-badge';
      badge.textContent = String(item.totalCount);
      rowDiv.appendChild(badge);

      nodeLi.appendChild(rowDiv);

      if (hasChildren) {
        var childrenUl = document.createElement('ul');
        childrenUl.className = 'tree-children';
        childrenUl.hidden = !expanded;

        for (var c = 0; c < item.children.length; c++) {
          var child = item.children[c];
          var childLi = document.createElement('li');
          childLi.className = 'tree-node';

          var childRow = document.createElement('div');
          childRow.className = 'tree-row';

          var childLink = document.createElement('a');
          childLink.className = 'tree-link';
          childLink.setAttribute('href', child.href);
          childLink.textContent = child.displayLabel;
          childRow.appendChild(childLink);

          var childBadge = document.createElement('span');
          childBadge.className = 'count-badge';
          childBadge.textContent = String(child.count);
          childRow.appendChild(childBadge);

          childLi.appendChild(childRow);
          childrenUl.appendChild(childLi);
        }

        nodeLi.appendChild(childrenUl);
      }

      frag.appendChild(nodeLi);
    }

    while (tree.firstChild) {
      tree.removeChild(tree.firstChild);
    }
    tree.appendChild(frag);
    return groups;
  }

  function populateCategoryGrid(groups) {
    var section = document.getElementById('categories');
    var grid = section ? section.querySelector('.category-grid') : null;
    if (!grid || grid.children.length > 0) {
      return;
    }
    if (!groups || groups.length === 0) {
      section.hidden = true;
      return;
    }

    var descriptors = [];
    if (groups.length === 1 && groups[0].children.length >= 2) {
      var subList = groups[0].children.slice(0, 4);
      for (var s = 0; s < subList.length; s++) {
        descriptors.push({
          title: subList[s].leaf || subList[s].displayLabel,
          desc: groups[0].name + ' · ' + subList[s].displayLabel,
          href: subList[s].href,
          count: subList[s].count
        });
      }
    } else {
      var topList = groups.slice(0, 4);
      for (var t = 0; t < topList.length; t++) {
        var grp = topList[t];
        var leafNames = [];
        for (var m = 0; m < grp.children.length && leafNames.length < 3; m++) {
          var leaf = grp.children[m].leaf || grp.children[m].displayLabel;
          if (leaf && leafNames.indexOf(leaf) === -1) {
            leafNames.push(leaf);
          }
        }
        descriptors.push({
          title: grp.name,
          desc: leafNames.length > 0 ? leafNames.join(' · ') : (grp.name + ' 관련 기록 모음'),
          href: grp.href,
          count: grp.totalCount
        });
      }
    }

    var frag = document.createDocumentFragment();
    for (var i = 0; i < descriptors.length; i++) {
      var d = descriptors[i];
      var card = document.createElement('article');
      card.className = 'category-card';
      card.setAttribute('tabindex', '0');
      card.setAttribute('role', 'link');
      card.setAttribute('data-card-href', d.href);

      var heading = document.createElement('h3');
      heading.className = 'category-name';
      var anchor = document.createElement('a');
      anchor.setAttribute('href', d.href);
      anchor.textContent = d.title;
      heading.appendChild(anchor);
      card.appendChild(heading);

      var desc = document.createElement('p');
      desc.className = 'category-desc';
      desc.textContent = d.desc;
      card.appendChild(desc);

      var countSpan = document.createElement('span');
      countSpan.className = 'category-count';
      countSpan.textContent = d.count + '편';
      card.appendChild(countSpan);

      frag.appendChild(card);
    }

    grid.appendChild(frag);
  }

  function initCategoryTree() {
    var tree = document.getElementById('categoryTree');
    var builtGroups = buildCategoryTreeFromFlatLabels(tree);
    if (builtGroups !== null) {
      populateCategoryGrid(builtGroups);
    }

    var toggles = document.querySelectorAll('.tree-toggle');
    for (var i = 0; i < toggles.length; i++) {
      toggles[i].addEventListener('click', function () {
        var node = this.closest('.tree-node');
        if (!node) {
          return;
        }
        var children = node.querySelector('.tree-children');
        if (!children) {
          return;
        }
        var expanded = this.getAttribute('aria-expanded') === 'true';
        var next = !expanded;
        this.setAttribute('aria-expanded', next ? 'true' : 'false');
        this.textContent = next ? '▾' : '▸';
        node.classList.toggle('is-expanded', next);
        children.hidden = !next;
      });
    }
  }

  function initMobileNav() {
    var toggle = document.querySelector('[data-mobile-nav-toggle]');
    var nav = document.getElementById('primaryNav');
    if (!toggle || !nav) {
      return;
    }
    toggle.addEventListener('click', function () {
      var open = nav.classList.toggle('is-open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  function initPopularFallback() {
    var fallback = document.querySelector('[data-popular-fallback]');
    if (!fallback) {
      return;
    }
    fetchAllFeedPosts({ maxResults: 4, maxPages: 1, useCache: true }).then(function (posts) {
      if (!posts || posts.length === 0) {
        return;
      }
      var ol = document.createElement('ol');
      ol.className = 'popular-list';
      var limit = Math.min(posts.length, 4);
      for (var i = 0; i < limit; i++) {
        var li = document.createElement('li');
        li.className = 'popular-item';

        var rank = document.createElement('span');
        rank.className = 'popular-rank';
        rank.textContent = '0' + (i + 1);

        var body = document.createElement('div');
        body.className = 'popular-body';

        var link = document.createElement('a');
        link.className = 'popular-link';
        link.href = sanitizeFeedUrl(posts[i].url);
        link.textContent = String(posts[i].title || '');

        body.appendChild(link);
        li.appendChild(rank);
        li.appendChild(body);
        ol.appendChild(li);
      }
      fallback.textContent = '';
      fallback.appendChild(ol);
    }).catch(function () {
      // Keep graceful SSR fallback message
    });
  }

  /* Blogger는 본문 자리의 ·, 〜 같은 문자를 &#183;, &#12316;으로 내보낸다. HTML은 이를
     되돌리지만 JSON-LD는 그대로 읽으므로, 구조화 데이터의 문자열만 원래 글자로 되돌린다. */
  function decodeEntities(text) {
    var box = document.createElement('textarea');
    return text.replace(/&(?:#\d+|#x[\da-f]+|[a-z][\da-z]*);/gi, function (entity) {
      box.innerHTML = entity;
      return box.value;
    });
  }

  function cleanStructuredData() {
    var blocks = document.querySelectorAll('script[type="application/ld+json"]');
    for (var i = 0; i < blocks.length; i++) {
      if (blocks[i].textContent.indexOf('&') === -1) {
        continue;
      }
      try {
        var data = JSON.parse(blocks[i].textContent, function (key, value) {
          return typeof value === 'string' ? decodeEntities(value) : value;
        });
        blocks[i].textContent = JSON.stringify(data, null, 2).replace(/</g, '\\u003c');
      } catch (e) {
        // Leave a block that is not valid JSON as it is
      }
    }
  }

  function initCore() {
    var saved = 'light';
    try {
      var stored = global.localStorage.getItem(THEME_KEY);
      if (stored === 'dark' || stored === 'light') {
        saved = stored;
      }
    } catch (e) {
      saved = document.documentElement.getAttribute('data-theme') || 'light';
    }
    setTheme(saved);

    var themeButtons = document.querySelectorAll('[data-theme-toggle]');
    for (var i = 0; i < themeButtons.length; i++) {
      themeButtons[i].addEventListener('click', function () {
        var current = document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
        setTheme(current === 'dark' ? 'light' : 'dark');
      });
    }

    cleanStructuredData();
    syncActiveNavigation();
    initLeafTagLabels();
    initSearchPopover();
    initStudyFilters();
    initCategoryTree();
    initMobileNav();
    initPopularFallback();
  }

  global.PKTheme = {
    version: '2.0.0',
    setTheme: setTheme,
    sanitizeHtml: sanitizeHtml,
    parseHierarchicalLabel: parseHierarchicalLabel,
    fetchAllFeedPosts: fetchAllFeedPosts,
    showToast: showToast
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initCore);
  } else {
    initCore();
  }
})(window);
