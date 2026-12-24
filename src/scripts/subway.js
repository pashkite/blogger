/* ==========================================================================
   PAshKite의 잡동사니 — 전철 노선도
   홈의 글을 라벨로 나눠 노선을 만든다. `공부-일본어-JLPT N5`는 일본어선,
   `블로그 운영`은 블로그 운영선이 된다. JS가 없으면 최신 글이 한 노선에 선다.
   ========================================================================== */
(function (global) {
  'use strict';

  function getLineName(card) {
    var source = card.querySelector('[data-all-labels]');
    var labels = card.getAttribute('data-labels') || (source ? source.textContent : '') || '';
    var first = labels.split(',')[0].trim();
    if (!first) {
      return '기타';
    }
    var segments = global.PKTheme.parseHierarchicalLabel(first).segments;
    return segments[1] || segments[0] || '기타';
  }

  function initSubwayLines() {
    var isHome = document.documentElement.getAttribute('data-page-type') === 'home';
    var section = document.getElementById('recentPosts');
    var grid = document.getElementById('latestPosts');
    if (!isHome || !section || !grid || !grid.querySelector('.post-card')) {
      return;
    }

    var names = [];
    var lines = {};
    var cards = grid.querySelectorAll('.post-card');
    for (var i = 0; i < cards.length; i++) {
      var name = getLineName(cards[i]);
      if (!Object.prototype.hasOwnProperty.call(lines, name)) {
        lines[name] = [];
        names.push(name);
      }
      lines[name].push(cards[i]);
    }

    var frag = document.createDocumentFragment();
    for (var n = 0; n < names.length; n++) {
      var line = document.createElement('section');
      line.className = 'subway-line subway-line-' + ((n % 5) + 1) + (lines[names[n]].length === 1 ? ' is-short' : '');

      var title = document.createElement('h2');
      title.className = 'line-title';
      title.textContent = names[n] + '선';
      line.appendChild(title);

      var track = document.createElement('div');
      track.className = 'post-grid';
      for (var c = 0; c < lines[names[n]].length; c++) {
        track.appendChild(lines[names[n]][c]);
      }
      line.appendChild(track);
      frag.appendChild(line);
    }

    cards[0].classList.add('is-latest');
    section.textContent = '';
    section.appendChild(frag);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initSubwayLines);
  } else {
    initSubwayLines();
  }
})(window);
