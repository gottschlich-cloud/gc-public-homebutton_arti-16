/*
 * Button "Als App speichern" (save as app): installs the website as an app on
 * the home screen of a phone or on the desktop.
 *
 * Usage: include homescreen.css, this script and a button
 *   <button type="button" class="button" data-homescreen hidden>Als App speichern</button>
 * The page needs a web app manifest (display "standalone"), but no service
 * worker: Chromium reports the page as installable without one.
 *
 * - Chromium (Chrome, Edge, Samsung Internet; Android and desktop): the button
 *   opens the browser's own install dialog (event beforeinstallprompt).
 *   Without the event it shows instructions via the browser menu.
 * - iPhone and iPad: Apple offers no API. The button shows instructions via
 *   "Share"; the first step depends on the browser.
 * - Safari on the Mac: instructions via File, Add to Dock.
 * - Started as an app: no button.
 */
(function () {
  'use strict';

  // icons for the instructions, redrawn after the browsers' own symbols
  var SYMBOLE = {
    teilen: '<svg class="ath-zeichen" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12M8 7l4-4 4 4"/><path d="M8 10H6v10h12V10h-2"/></svg>',
    mehr:   '<svg class="ath-zeichen" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><circle class="ath-punkt" cx="8" cy="12" r="1"/><circle class="ath-punkt" cx="12" cy="12" r="1"/><circle class="ath-punkt" cx="16" cy="12" r="1"/></svg>',
    plus:   '<svg class="ath-zeichen" viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="3.5" width="17" height="17" rx="4"/><path d="M12 8v8M8 12h8"/></svg>',
    menue:  '<svg class="ath-zeichen" viewBox="0 0 24 24" aria-hidden="true"><circle class="ath-punkt" cx="12" cy="5" r="1.5"/><circle class="ath-punkt" cx="12" cy="12" r="1.5"/><circle class="ath-punkt" cx="12" cy="19" r="1.5"/></svg>',
    punkte: '<svg class="ath-zeichen" viewBox="0 0 24 24" aria-hidden="true"><circle class="ath-punkt" cx="5" cy="12" r="1.5"/><circle class="ath-punkt" cx="12" cy="12" r="1.5"/><circle class="ath-punkt" cx="19" cy="12" r="1.5"/></svg>',
    burger: '<svg class="ath-zeichen" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/></svg>',
    zu:     '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>'
  };

  var TEXTE = {
    titel: 'Als App speichern',
    schliessen: 'Schließen',
    // first step on iPhone and iPad, per browser
    teilen: {
      safari: 'Tippen Sie auf <strong>Teilen</strong> %teilen. Sehen Sie das Symbol nicht, tippen Sie zuerst auf %mehr.',
      menue:  'Tippen Sie auf das Menü %burger und dann auf <strong>Teilen</strong> %teilen.',
      chrome: 'Tippen Sie in der Adresszeile auf <strong>Teilen</strong> %teilen. Sehen Sie das Symbol nicht, tippen Sie zuerst auf %punkte.'
    },
    ios: [
      'Wählen Sie <strong>Zum Home-Bildschirm</strong> %plus, falls nötig weiter unten in der Liste.',
      'Bestätigen Sie mit <strong>Hinzufügen</strong>.'
    ],
    android: [
      'Öffnen Sie das Menü des Browsers %menue.',
      'Wählen Sie <strong>App installieren</strong> oder <strong>Zum Startbildschirm hinzufügen</strong>.',
      'Bestätigen Sie mit <strong>Installieren</strong> bzw. <strong>Hinzufügen</strong>.'
    ],
    // desktop, per browser; Chrome and Edge only need this when they did not
    // fire the event, for example because the app is already installed
    desktop: {
      chrome: [
        'Öffnen Sie das Menü des Browsers %menue.',
        'Wählen Sie <strong>Streamen, speichern und teilen</strong> und dann <strong>Seite als App installieren</strong>.',
        'Bestätigen Sie mit <strong>Installieren</strong>.'
      ],
      edge: [
        'Öffnen Sie das Menü des Browsers %punkte.',
        'Wählen Sie <strong>Apps</strong> und dann <strong>Diese Website als App installieren</strong>.',
        'Bestätigen Sie mit <strong>Installieren</strong>.'
      ],
      safari: [
        'Wählen Sie in der Menüleiste <strong>Ablage</strong> und dann <strong>Zum Dock hinzufügen</strong>.',
        'Bestätigen Sie mit <strong>Hinzufügen</strong>.'
      ],
      firefox: [
        'Firefox legt Websites nicht zuverlässig als App an. Öffnen Sie die Seite in Chrome, Edge oder Safari und klicken Sie dort auf <strong>Als App speichern</strong>.'
      ]
    },
    hinweis: {
      mobil:   'Seite aus einer anderen App heraus geöffnet, etwa aus Mail oder einem Messenger? Dann öffnen Sie sie zuerst im Browser.',
      chrome:  'Ist die Website schon als App installiert, bietet der Browser an dieser Stelle an, sie zu öffnen.',
      edge:    'Ist die Website schon als App installiert, bietet der Browser an dieser Stelle an, sie zu öffnen.',
      safari:  'Zum Dock hinzufügen gibt es ab macOS 14 (Sonoma).',
      firefox: ''
    }
  };

  var ua = navigator.userAgent;
  // iPadOS claims to be a Mac, the touchscreen gives it away
  var ios = /iphone|ipad|ipod/i.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
  // Edge and Firefox reach "Share" via their menu, Chrome via the address bar
  var iosBrowser = /EdgiOS|FxiOS/.test(ua) ? 'menue' : /CriOS/.test(ua) ? 'chrome' : 'safari';
  var android = /android/i.test(ua);
  // desktop: Firefox, Edge, Safari on the Mac, otherwise Chromium (Chrome, Opera, Brave)
  var desktopBrowser = /Firefox\//.test(ua) ? 'firefox'
    : /Edg\//.test(ua) ? 'edge'
    : /Safari\//.test(ua) && !/Chrome\/|Chromium\//.test(ua) ? 'safari'
    : 'chrome';
  var installiert = false;

  // Chromium reports an installable page with this event; we keep it and use
  // it to open the browser's install dialog from our button.
  var angebot = null;
  var dialog = null;

  function alsApp() {
    return navigator.standalone === true || window.matchMedia('(display-mode: standalone)').matches;
  }

  function buttons() {
    return document.querySelectorAll('[data-homescreen]');
  }

  function aktualisieren() {
    var zeigen = !alsApp() && !installiert;
    buttons().forEach(function (btn) {
      btn.hidden = !zeigen;
    });
  }

  function schliessen() {
    if (dialog && dialog.hasAttribute('open')) {
      if (typeof dialog.close === 'function') {
        dialog.close();
      } else {
        dialog.removeAttribute('open');
      }
    }
  }

  function dialogBauen() {
    dialog = document.createElement('dialog');
    dialog.className = 'ath-dialog';
    dialog.setAttribute('aria-labelledby', 'ath-titel');
    dialog.innerHTML =
      '<div class="ath-inhalt">' +
      '<div class="ath-kopf">' +
        '<img class="ath-appicon" alt="">' +
        '<h2 id="ath-titel"></h2>' +
        '<button type="button" class="ath-schliessen">' + SYMBOLE.zu + '</button>' +
      '</div>' +
      '<ol class="ath-schritte"></ol>' +
      '<p class="ath-hinweis"></p>' +
      '</div>';

    var icon = document.querySelector('link[rel="apple-touch-icon"]');
    var img = dialog.querySelector('.ath-appicon');
    if (icon) {
      img.src = icon.href;
    } else {
      img.remove();
    }
    dialog.querySelector('#ath-titel').textContent = TEXTE.titel;
    dialog.querySelector('.ath-schliessen').setAttribute('aria-label', TEXTE.schliessen);
    dialog.querySelector('.ath-schliessen').addEventListener('click', schliessen);
    var hinweis = TEXTE.hinweis[(ios || android) ? 'mobil' : desktopBrowser];
    if (hinweis) {
      dialog.querySelector('.ath-hinweis').textContent = hinweis;
    } else {
      dialog.querySelector('.ath-hinweis').remove();
    }

    var schritte = ios ? [TEXTE.teilen[iosBrowser]].concat(TEXTE.ios)
      : android ? TEXTE.android
      : TEXTE.desktop[desktopBrowser];
    // %name becomes an icon; the word before it and a following full stop or
    // comma stay on the same line
    dialog.querySelector('.ath-schritte').innerHTML = schritte.map(function (schritt) {
      return '<li>' + schritt.replace(/(<strong>[^<]*<\/strong>|[^\s<>]+) %(\w+)([.,]?)/g, function (treffer, wort, name, zeichen) {
        return SYMBOLE[name] ? '<span class="ath-fest">' + wort + ' ' + SYMBOLE[name] + zeichen + '</span>' : treffer;
      }) + '</li>';
    }).join('');

    // a tap next to the instructions closes them (the padding sits on
    // .ath-inhalt, so the dialog itself is the target only outside the box)
    dialog.addEventListener('click', function (e) {
      if (e.target === dialog) {
        schliessen();
      }
    });
    document.body.appendChild(dialog);
  }

  function anleitungZeigen() {
    if (!dialog) {
      dialogBauen();
    }
    if (typeof dialog.showModal === 'function') {
      dialog.showModal();
    } else {
      dialog.setAttribute('open', '');
    }
  }

  function klick() {
    if (angebot) {
      var aufruf = angebot;
      angebot = null; // an event can open the dialog only once
      aufruf.prompt();
      aufruf.userChoice.then(aktualisieren, aktualisieren);
    } else {
      anleitungZeigen();
    }
  }

  window.addEventListener('beforeinstallprompt', function (e) {
    e.preventDefault();
    angebot = e;
    aktualisieren();
  });

  window.addEventListener('appinstalled', function () {
    angebot = null;
    installiert = true;
    aktualisieren();
    schliessen();
  });

  function start() {
    buttons().forEach(function (btn) {
      btn.addEventListener('click', klick);
    });
    aktualisieren();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();
