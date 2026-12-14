/* Comic panel controls, and chapter keys on text pages.
   Chapter buttons are ordinary links.
   On a comic, arrow keys and a horizontal swipe follow the image buttons.
   On a text chapter, arrow keys follow the chapter buttons unless focus
   is in a field. ES5, so the X in-app browser can run it. */
(function () {
  function installChapterKeys() {
    var bar = document.querySelector('.reader-bar');
    if (!bar) return;
    document.addEventListener('keydown', function (e) {
      var key;
      var dir = 0;
      var t;
      var tag;
      var link;
      if (!e || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
      key = e.key || e.keyCode;
      if (key === 'ArrowLeft' || key === 37) dir = -1;
      else if (key === 'ArrowRight' || key === 39) dir = 1;
      else return;
      t = e.target;
      tag = t && t.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || tag === 'VIDEO' || tag === 'AUDIO') return;
      if (t && t.isContentEditable) return;
      link = bar.querySelector(dir < 0 ? 'a[data-nav="chapter-prev"]' : 'a[data-nav="chapter-next"]');
      if (!link) return;
      e.preventDefault();
      location.href = link.href;
    }, false);
  }

  var root = document.querySelector('.comic');
  if (!root || !root.querySelector) {
    installChapterKeys();
    return;
  }

  function frames() {
    return root.querySelectorAll('.comic-frame');
  }

  function current() {
    var list = frames();
    var hash = (location.hash || '').replace(/^#/, '');
    var i;
    if (hash) {
      for (i = 0; i < list.length; i++) {
        if (list[i].id === hash) return list[i];
      }
    }
    return list.length ? list[0] : null;
  }

  function imageLink(frame, dir) {
    if (!frame) return null;
    var sel = dir < 0 ? 'a[data-nav="image-prev"]' : 'a[data-nav="image-next"]';
    return frame.querySelector(sel);
  }

  function warm(frame) {
    var img;
    if (!frame) return;
    img = frame.querySelector('img');
    if (img && img.getAttribute('loading') === 'lazy') img.setAttribute('loading', 'eager');
  }

  function preloadAround() {
    var list = frames();
    var frame = current();
    var i;
    for (i = 0; i < list.length; i++) {
      if (list[i] === frame) {
        warm(list[i]);
        if (i > 0) warm(list[i - 1]);
        if (list[i + 1]) warm(list[i + 1]);
        return;
      }
    }
  }

  function go(dir) {
    var link = imageLink(current(), dir);
    var href;
    var again;
    if (!link) return;
    href = link.getAttribute('href') || '';
    if (!href || href === '#') return;
    if (href.charAt(0) === '#') {
      if (location.hash === href) {
        again = document.getElementById(href.substring(1));
        if (again && again.focus) again.focus();
        return;
      }
      location.hash = href;
      return;
    }
    location.href = link.href;
  }

  document.addEventListener('keydown', function (e) {
    var key;
    var dir = 0;
    var t;
    var tag;
    if (!e || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
    key = e.key || e.keyCode;
    if (key === 'ArrowLeft' || key === 37) dir = -1;
    else if (key === 'ArrowRight' || key === 39) dir = 1;
    else return;
    t = e.target;
    tag = t && t.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || tag === 'VIDEO' || tag === 'AUDIO') return;
    if (t && t.isContentEditable) return;
    e.preventDefault();
    go(dir);
  }, false);

  window.addEventListener('hashchange', function () {
    var frame = current();
    preloadAround();
    if (frame && frame.focus) frame.focus();
  }, false);

  var startX = null;
  var startY = null;
  var tracking = false;

  function controlTarget(node) {
    while (node && node !== root) {
      if (node.getAttribute && node.getAttribute('data-nav')) return true;
      node = node.parentNode;
    }
    return false;
  }

  root.addEventListener('touchstart', function (e) {
    if (!e.touches || e.touches.length !== 1 || controlTarget(e.target)) {
      tracking = false;
      return;
    }
    startX = e.touches[0].clientX;
    startY = e.touches[0].clientY;
    tracking = true;
  }, false);

  root.addEventListener('touchend', function (e) {
    var dx;
    var dy;
    if (!tracking || startX === null || !e.changedTouches || !e.changedTouches.length) {
      tracking = false;
      return;
    }
    dx = e.changedTouches[0].clientX - startX;
    dy = e.changedTouches[0].clientY - startY;
    tracking = false;
    startX = null;
    if (Math.abs(dx) < 48 || Math.abs(dx) < Math.abs(dy) * 1.2) return;
    go(dx < 0 ? 1 : -1);
  }, false);

  root.addEventListener('touchcancel', function () {
    tracking = false;
    startX = null;
  }, false);

  preloadAround();
})();
