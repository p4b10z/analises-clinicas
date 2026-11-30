"use strict";

(function () {
  var sidebarStorageKey = "adminHMD.sidebarMini";
  var themeStorageKey = "adminHMD.colorTheme";
  var desktopMedia = "(min-width: 992px)";

  // Executa a função quando o DOM estiver pronto
  function onReady(callback) {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", callback);
      return;
    }
    callback();
  }

  // Verifica se o navegador permite usar o localStorage (para não quebrar no Vercel)
  function canUseStorage() {
    try {
      var testKey = sidebarStorageKey + ".test";
      window.localStorage.setItem(testKey, "1");
      window.localStorage.removeItem(testKey);
      return true;
    } catch (error) {
      return false;
    }
  }

  onReady(function () {
    var body = document.body;
    var sidebarToggle = document.querySelector("[data-sidebar-toggle]");
    var themeToggles = document.querySelectorAll("[data-theme-toggle]");
    var themeIcons = document.querySelectorAll("[data-theme-icon]");
    var closeButtons = document.querySelectorAll("[data-sidebar-close]");
    var sidebarLinks = document.querySelectorAll(".sidebar-nav .nav-link");
    var storageAvailable = canUseStorage();

    // ==========================================
    // 1. LÓGICA DO TEMA (DARK/LIGHT)
    // ==========================================
    function updateThemeControls(theme) {
      var iconClass = theme === "dark" ? "bi bi-sun" : "bi bi-moon-stars";
      Array.prototype.forEach.call(themeIcons, function (icon) {
        icon.className = iconClass;
      });
    }

    function applyTheme(theme) {
      document.documentElement.setAttribute("data-theme", theme);
      document.documentElement.setAttribute("data-bs-theme", theme);
      if (storageAvailable) {
        window.localStorage.setItem(themeStorageKey, theme);
      }
      updateThemeControls(theme);
    }

    function initThemeToggle() {
      var currentTheme = document.documentElement.getAttribute("data-theme") || "light";
      updateThemeControls(currentTheme);

      Array.prototype.forEach.call(themeToggles, function (button) {
        button.addEventListener("click", function () {
          var isDark = document.documentElement.getAttribute("data-theme") === "dark";
          applyTheme(isDark ? "light" : "dark");
        });
      });
    }

    initThemeToggle();

    // ==========================================
    // 2. LÓGICA DO MENU LATERAL (SIDEBAR)
    // ==========================================
    if (sidebarToggle) {
      function setToggleExpanded() {
        var expanded = window.matchMedia(desktopMedia).matches
          ? !body.classList.contains("sidebar-mini")
          : body.classList.contains("sidebar-open");
        sidebarToggle.setAttribute("aria-expanded", String(expanded));
      }

      function closeMobileSidebar() {
        body.classList.remove("sidebar-open");
        setToggleExpanded();
      }

      function toggleSidebar() {
        if (window.matchMedia(desktopMedia).matches) {
          body.classList.toggle("sidebar-mini");
          if (storageAvailable) {
            window.localStorage.setItem(sidebarStorageKey, body.classList.contains("sidebar-mini"));
          }
        } else {
          body.classList.toggle("sidebar-open");
        }
        setToggleExpanded();
      }

      function addCloseHandlers(items) {
        Array.prototype.forEach.call(items, function (item) {
          item.addEventListener("click", function () {
            // Fecha a gaveta no mobile apenas se não for um botão de abrir submenu
            if (!window.matchMedia(desktopMedia).matches && !item.hasAttribute("data-bs-toggle")) {
              closeMobileSidebar();
            }
          });
        });
      }

      if (storageAvailable && window.localStorage.getItem(sidebarStorageKey) === "true" && window.matchMedia(desktopMedia).matches) {
        body.classList.add("sidebar-mini");
      }

      sidebarToggle.addEventListener("click", toggleSidebar);
      addCloseHandlers(closeButtons);
      addCloseHandlers(sidebarLinks);
      setToggleExpanded();

      window.matchMedia(desktopMedia).addEventListener("change", function () {
        if (window.matchMedia(desktopMedia).matches) {
          body.classList.remove("sidebar-open");
        } else {
          body.classList.remove("sidebar-mini");
        }
        setToggleExpanded();
      });
    }

    // ==========================================
    // 3. VALIDAÇÃO DE FORMULÁRIOS (Bootstrap)
    // ==========================================
    // Para usar, adicione a classe 'needs-validation' na tag <form> e 'novalidate' nela.
    var forms = document.querySelectorAll('.needs-validation');
    Array.prototype.slice.call(forms).forEach(function (form) {
      form.addEventListener('submit', function (event) {
        if (!form.checkValidity()) {
          event.preventDefault();
          event.stopPropagation();
        }
        form.classList.add('was-validated');
      }, false);
    });

    // ==========================================
    // 4. BUSCA EM TABELAS (Filtro em tempo real)
    // ==========================================
    // No HTML, use: <input data-table-search="minhaTabela">
    // Na tabela, use: <table id="minhaTabela">
    var searchInputs = document.querySelectorAll("[data-table-search]");
    Array.prototype.forEach.call(searchInputs, function (input) {
      var tableId = input.getAttribute("data-table-search");
      var table = document.getElementById(tableId);

      if (!table) return;

      input.addEventListener("input", function () {
        var query = input.value.trim().toLowerCase();
        var rows = table.querySelectorAll("tbody tr");

        Array.prototype.forEach.call(rows, function (row) {
          // Ignora linhas de "Nenhum resultado"
          if (row.querySelector('td[colspan]')) return; 
          
          var text = row.textContent.toLowerCase();
          row.style.display = text.indexOf(query) === -1 ? "none" : "";
        });
      });
    });

    // ==========================================
    // 5. MÁSCARAS DE INPUT (CPF, Telefone, etc)
    // ==========================================
    // No HTML, use: <input class="mask-cpf"> ou <input class="mask-phone">
    var cpfInputs = document.querySelectorAll(".mask-cpf");
    Array.prototype.forEach.call(cpfInputs, function (input) {
      input.addEventListener("input", function (e) {
        var value = e.target.value.replace(/\D/g, "");
        if (value.length > 11) value = value.slice(0, 11);
        value = value.replace(/(\d{3})(\d)/, "$1.$2");
        value = value.replace(/(\d{3})(\d)/, "$1.$2");
        value = value.replace(/(\d{3})(\d{1,2})$/, "$1-$2");
        e.target.value = value;
      });
    });

    // ==========================================
    // 6. PREVENÇÃO DE DUPLO CLIQUE (Anti-spam)
    // ==========================================
    // Impede que o botão seja clicado duas vezes e envie dados duplicados
    var formsToSubmit = document.querySelectorAll("form");
    Array.prototype.forEach.call(formsToSubmit, function (form) {
      form.addEventListener("submit", function () {
        var submitButton = form.querySelector('button[type="submit"]');
        if (submitButton) {
          setTimeout(function() {
            submitButton.disabled = true;
            submitButton.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span> Processando...';
          }, 10);
        }
      });
    });

  });
})();