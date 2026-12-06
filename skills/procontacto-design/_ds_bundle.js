/* @ds-bundle: {"format":3,"namespace":"ProContactoDesignSystem_019dd0","components":[],"sourceHashes":{"ui_kits/website/components/Chrome.jsx":"fe08eaf5b1ec","ui_kits/website/components/ContactForm.jsx":"9b1f2e5dfedc","ui_kits/website/components/Sections.jsx":"b8c9b1995569"},"inlinedExternals":[],"unexposedExports":[]} */

(() => {

const __ds_ns = (window.ProContactoDesignSystem_019dd0 = window.ProContactoDesignSystem_019dd0 || {});

const __ds_scope = {};

(__ds_ns.__errors = __ds_ns.__errors || []);

// ui_kits/website/components/Chrome.jsx
try { (() => {
/* UI Kit — ProContacto website
   Components share global scope; load AFTER react + babel + colors_and_type.css */

/* === NavBar ============================================================= */
function PCNavBar({
  active = "home",
  onNavigate
}) {
  const items = [{
    id: "home",
    label: "Inicio"
  }, {
    id: "servicios",
    label: "Servicios"
  }, {
    id: "casos",
    label: "Casos"
  }, {
    id: "nosotros",
    label: "Nosotros"
  }, {
    id: "contacto",
    label: "Contacto"
  }];
  return /*#__PURE__*/React.createElement("header", {
    className: "pc-nav"
  }, /*#__PURE__*/React.createElement("a", {
    href: "#",
    className: "pc-nav__brand",
    onClick: e => {
      e.preventDefault();
      onNavigate && onNavigate("home");
    }
  }, /*#__PURE__*/React.createElement("img", {
    src: "../../assets/logo/logo_white.png",
    alt: "ProContacto"
  })), /*#__PURE__*/React.createElement("nav", {
    className: "pc-nav__items"
  }, items.map(i => /*#__PURE__*/React.createElement("a", {
    key: i.id,
    href: "#",
    className: "pc-nav__item " + (i.id === active ? "is-active" : ""),
    onClick: e => {
      e.preventDefault();
      onNavigate && onNavigate(i.id);
    }
  }, i.label))), /*#__PURE__*/React.createElement("a", {
    href: "#",
    className: "pc-btn pc-btn--primary pc-btn--sm",
    onClick: e => {
      e.preventDefault();
      onNavigate && onNavigate("contacto");
    }
  }, "Hablemos de tu negocio"));
}

/* === Footer ============================================================= */
function PCFooter() {
  return /*#__PURE__*/React.createElement("footer", {
    className: "pc-footer"
  }, /*#__PURE__*/React.createElement("div", {
    className: "pc-footer__grid"
  }, /*#__PURE__*/React.createElement("div", {
    className: "pc-footer__brand"
  }, /*#__PURE__*/React.createElement("img", {
    src: "../../assets/logo/logo_white.png",
    alt: "ProContacto"
  }), /*#__PURE__*/React.createElement("p", {
    className: "pc-anclaje",
    style: {
      marginTop: 8
    }
  }, "Soluciones tecnol\xF3gicas integrales"), /*#__PURE__*/React.createElement("p", {
    className: "pc-footer__slogan"
  }, "Aliados en tu transformaci\xF3n.")), /*#__PURE__*/React.createElement("div", null, /*#__PURE__*/React.createElement("div", {
    className: "pc-footer__h"
  }, "Servicios"), /*#__PURE__*/React.createElement("ul", null, /*#__PURE__*/React.createElement("li", null, "Consultor\xEDa estrat\xE9gica"), /*#__PURE__*/React.createElement("li", null, "Salesforce Implementation"), /*#__PURE__*/React.createElement("li", null, "Software Factory"), /*#__PURE__*/React.createElement("li", null, "Integraci\xF3n de IA"), /*#__PURE__*/React.createElement("li", null, "Habilitaci\xF3n comercial"))), /*#__PURE__*/React.createElement("div", null, /*#__PURE__*/React.createElement("div", {
    className: "pc-footer__h"
  }, "Compa\xF1\xEDa"), /*#__PURE__*/React.createElement("ul", null, /*#__PURE__*/React.createElement("li", null, "Nosotros"), /*#__PURE__*/React.createElement("li", null, "Casos de \xE9xito"), /*#__PURE__*/React.createElement("li", null, "Aliados"), /*#__PURE__*/React.createElement("li", null, "Carreras"))), /*#__PURE__*/React.createElement("div", null, /*#__PURE__*/React.createElement("div", {
    className: "pc-footer__h"
  }, "Oficinas"), /*#__PURE__*/React.createElement("ul", null, /*#__PURE__*/React.createElement("li", null, "Ciudad de M\xE9xico \xB7 MX"), /*#__PURE__*/React.createElement("li", null, "Buenos Aires \xB7 AR"), /*#__PURE__*/React.createElement("li", null, "Bogot\xE1 \xB7 CO")), /*#__PURE__*/React.createElement("a", {
    href: "#",
    className: "pc-btn pc-btn--secondary pc-btn--sm",
    style: {
      marginTop: 14
    }
  }, "Hablemos de tu negocio"))), /*#__PURE__*/React.createElement("div", {
    className: "pc-footer__legal"
  }, /*#__PURE__*/React.createElement("span", null, "\xA9 2026 ProContacto. Todos los derechos reservados."), /*#__PURE__*/React.createElement("span", null, "Privacidad \xB7 T\xE9rminos \xB7 Cookies")));
}
Object.assign(window, {
  PCNavBar,
  PCFooter
});
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/website/components/Chrome.jsx", error: String((e && e.message) || e) }); }

// ui_kits/website/components/ContactForm.jsx
try { (() => {
/* UI Kit — ProContacto website : contact form */

function PCContactForm({
  onSent
}) {
  const [state, setState] = React.useState({
    nombre: "",
    email: "",
    empresa: "",
    tel: "",
    mensaje: ""
  });
  const [sent, setSent] = React.useState(false);
  const set = k => e => setState({
    ...state,
    [k]: e.target.value
  });
  const submit = e => {
    e.preventDefault();
    setSent(true);
    onSent && onSent(state);
  };
  if (sent) {
    return /*#__PURE__*/React.createElement("div", {
      className: "pc-form pc-form--sent"
    }, /*#__PURE__*/React.createElement("div", {
      className: "pc-form__check"
    }, /*#__PURE__*/React.createElement("i", {
      "data-lucide": "check"
    })), /*#__PURE__*/React.createElement("h3", {
      className: "pc-h3",
      style: {
        margin: 0
      }
    }, "Recibimos tu mensaje, ", state.nombre.split(" ")[0] || "gracias", "."), /*#__PURE__*/React.createElement("p", {
      className: "pc-body",
      style: {
        color: "rgba(255,255,255,.75)"
      }
    }, "Un consultor de ProContacto te contactar\xE1 en menos de 24 horas h\xE1biles."), /*#__PURE__*/React.createElement("p", {
      className: "pc-overline",
      style: {
        color: "#99CCFF"
      }
    }, "Aliados en tu transformaci\xF3n."));
  }
  return /*#__PURE__*/React.createElement("form", {
    className: "pc-form",
    onSubmit: submit
  }, /*#__PURE__*/React.createElement("div", {
    className: "pc-form__row"
  }, /*#__PURE__*/React.createElement("label", null, "Nombre completo", /*#__PURE__*/React.createElement("input", {
    value: state.nombre,
    onChange: set("nombre"),
    placeholder: "Mar\xEDa Sol\xEDs",
    required: true
  })), /*#__PURE__*/React.createElement("label", null, "Empresa", /*#__PURE__*/React.createElement("input", {
    value: state.empresa,
    onChange: set("empresa"),
    placeholder: "Tu empresa",
    required: true
  }))), /*#__PURE__*/React.createElement("div", {
    className: "pc-form__row"
  }, /*#__PURE__*/React.createElement("label", null, "Email corporativo", /*#__PURE__*/React.createElement("input", {
    type: "email",
    value: state.email,
    onChange: set("email"),
    placeholder: "maria@empresa.com",
    required: true
  })), /*#__PURE__*/React.createElement("label", null, "Tel\xE9fono", /*#__PURE__*/React.createElement("input", {
    value: state.tel,
    onChange: set("tel"),
    placeholder: "+52 \u2026"
  }))), /*#__PURE__*/React.createElement("label", null, "Cu\xE9ntanos tu reto", /*#__PURE__*/React.createElement("textarea", {
    value: state.mensaje,
    onChange: set("mensaje"),
    rows: "4",
    placeholder: "\xBFQu\xE9 quieres transformar?",
    required: true
  })), /*#__PURE__*/React.createElement("button", {
    className: "pc-btn pc-btn--primary pc-btn--lg",
    type: "submit"
  }, "Hablemos de tu negocio"), /*#__PURE__*/React.createElement("p", {
    className: "pc-caption",
    style: {
      marginTop: 6
    }
  }, "Te respondemos en menos de 24 horas h\xE1biles."));
}
Object.assign(window, {
  PCContactForm
});
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/website/components/ContactForm.jsx", error: String((e && e.message) || e) }); }

// ui_kits/website/components/Sections.jsx
try { (() => {
/* UI Kit — ProContacto website : hero & content blocks */

function PCHero({
  onCta
}) {
  return /*#__PURE__*/React.createElement("section", {
    className: "pc-hero"
  }, /*#__PURE__*/React.createElement("div", {
    className: "pc-hero__glow"
  }), /*#__PURE__*/React.createElement("div", {
    className: "pc-hero__inner"
  }, /*#__PURE__*/React.createElement("div", {
    className: "pc-overline",
    style: {
      color: "#99CCFF"
    }
  }, "Soluciones tecnol\xF3gicas integrales"), /*#__PURE__*/React.createElement("h1", {
    className: "pc-hero__title"
  }, "Aliados en tu", /*#__PURE__*/React.createElement("br", null), "transformaci\xF3n."), /*#__PURE__*/React.createElement("p", {
    className: "pc-hero__sub"
  }, "Dise\xF1amos e implementamos soluciones tecnol\xF3gicas adaptadas a tu negocio para que tu equipo las adopte y tus resultados sean medibles."), /*#__PURE__*/React.createElement("div", {
    className: "pc-hero__ctas"
  }, /*#__PURE__*/React.createElement("button", {
    className: "pc-btn pc-btn--primary pc-btn--lg",
    onClick: onCta
  }, "Hablemos de tu negocio"), /*#__PURE__*/React.createElement("a", {
    href: "#servicios",
    className: "pc-btn pc-btn--ghost pc-btn--lg"
  }, "Ver servicios \u2192")), /*#__PURE__*/React.createElement("div", {
    className: "pc-hero__partners"
  }, /*#__PURE__*/React.createElement("span", {
    className: "pc-overline",
    style: {
      color: "rgba(255,255,255,.45)"
    }
  }, "Aliados"), /*#__PURE__*/React.createElement("span", {
    className: "pc-partner"
  }, "Salesforce Partner"), /*#__PURE__*/React.createElement("span", {
    className: "pc-partner"
  }, "AWS"), /*#__PURE__*/React.createElement("span", {
    className: "pc-partner"
  }, "HubSpot"), /*#__PURE__*/React.createElement("span", {
    className: "pc-partner"
  }, "Genesys"))));
}
function PCPillars() {
  const data = [{
    n: "01",
    t: "Integral",
    d: "Cubre todo el ciclo: consultoría, implementación, software, IA y comercial."
  }, {
    n: "02",
    t: "Personalizado",
    d: "Sin paquetes estándar. Cada solución se adapta al negocio del cliente."
  }, {
    n: "03",
    t: "Certificado",
    d: "Equipo con certificaciones, experiencia LATAM y trayectoria probada."
  }, {
    n: "04",
    t: "Tecnología",
    d: "Aliados con las mejores tecnologías del mercado, agnóstico de herramienta."
  }];
  return /*#__PURE__*/React.createElement("section", {
    className: "pc-section"
  }, /*#__PURE__*/React.createElement("div", {
    className: "pc-section__head"
  }, /*#__PURE__*/React.createElement("span", {
    className: "pc-overline"
  }, "\xBFPor qu\xE9 ProContacto?"), /*#__PURE__*/React.createElement("h2", {
    className: "pc-h2"
  }, "Servicio integral, ejecutado por un equipo certificado.")), /*#__PURE__*/React.createElement("div", {
    className: "pc-pillars"
  }, data.map(p => /*#__PURE__*/React.createElement("div", {
    className: "pc-pillar",
    key: p.n
  }, /*#__PURE__*/React.createElement("div", {
    className: "pc-pillar__num"
  }, p.n), /*#__PURE__*/React.createElement("div", {
    className: "pc-pillar__name"
  }, p.t), /*#__PURE__*/React.createElement("div", {
    className: "pc-pillar__desc"
  }, p.d)))));
}
function PCServices() {
  const data = [{
    i: "compass",
    t: "Consultoría",
    d: "Diagnóstico, roadmap y arquitectura de soluciones."
  }, {
    i: "cloud-cog",
    t: "Salesforce",
    d: "Sales Cloud, Service Cloud, Marketing Cloud, Data Cloud."
  }, {
    i: "code-2",
    t: "Software Factory",
    d: "Desarrollo a medida, integraciones y portales."
  }, {
    i: "sparkles",
    t: "Integración de IA",
    d: "Agentes, modelos y procesos automatizados."
  }, {
    i: "trending-up",
    t: "Habilitación comercial",
    d: "Capacitación y adopción de tu equipo de ventas."
  }, {
    i: "shield-check",
    t: "Continuidad",
    d: "Soporte, gobernanza y evolución continua."
  }];
  return /*#__PURE__*/React.createElement("section", {
    className: "pc-section pc-section--alt",
    id: "servicios"
  }, /*#__PURE__*/React.createElement("div", {
    className: "pc-section__head"
  }, /*#__PURE__*/React.createElement("span", {
    className: "pc-overline"
  }, "Servicios"), /*#__PURE__*/React.createElement("h2", {
    className: "pc-h2"
  }, "Un solo socio para tu transformaci\xF3n digital.")), /*#__PURE__*/React.createElement("div", {
    className: "pc-services"
  }, data.map(s => /*#__PURE__*/React.createElement("article", {
    className: "pc-service",
    key: s.t
  }, /*#__PURE__*/React.createElement("div", {
    className: "pc-service__icon"
  }, /*#__PURE__*/React.createElement("i", {
    "data-lucide": s.i
  })), /*#__PURE__*/React.createElement("h3", {
    className: "pc-h3",
    style: {
      margin: 0
    }
  }, s.t), /*#__PURE__*/React.createElement("p", {
    className: "pc-body-sm",
    style: {
      color: "rgba(255,255,255,.7)",
      margin: 0
    }
  }, s.d), /*#__PURE__*/React.createElement("a", {
    href: "#",
    className: "pc-link"
  }, "Saber m\xE1s \u2192")))));
}
function PCCases() {
  const data = [{
    tag: "Salesforce · Banca",
    h: "+38% en pipeline",
    d: "Una financiera regional unificó 4 fuentes de leads y automatizó la asignación al equipo comercial."
  }, {
    tag: "Software Factory · Retail",
    h: "−52% en tiempo de cierre",
    d: "Portal B2B con catálogo, cotización y firma electrónica integrados al ERP."
  }, {
    tag: "IA · Servicios",
    h: "+24 NPS",
    d: "Asistente conversacional para atención posventa, integrado a Service Cloud."
  }];
  return /*#__PURE__*/React.createElement("section", {
    className: "pc-section",
    id: "casos"
  }, /*#__PURE__*/React.createElement("div", {
    className: "pc-section__head"
  }, /*#__PURE__*/React.createElement("span", {
    className: "pc-overline"
  }, "Casos de \xE9xito"), /*#__PURE__*/React.createElement("h2", {
    className: "pc-h2"
  }, "Resultados medibles, no promesas.")), /*#__PURE__*/React.createElement("div", {
    className: "pc-cases"
  }, data.map((c, i) => /*#__PURE__*/React.createElement("article", {
    className: "pc-case",
    key: i
  }, /*#__PURE__*/React.createElement("div", {
    className: "pc-overline",
    style: {
      color: "#99CCFF"
    }
  }, c.tag), /*#__PURE__*/React.createElement("div", {
    className: "pc-case__h"
  }, c.h), /*#__PURE__*/React.createElement("p", {
    className: "pc-body-sm",
    style: {
      color: "rgba(255,255,255,.75)",
      margin: 0
    }
  }, c.d), /*#__PURE__*/React.createElement("a", {
    href: "#",
    className: "pc-link"
  }, "Ver caso \u2192")))));
}
function PCCTABand({
  onCta
}) {
  return /*#__PURE__*/React.createElement("section", {
    className: "pc-cta-band"
  }, /*#__PURE__*/React.createElement("div", {
    className: "pc-cta-band__inner"
  }, /*#__PURE__*/React.createElement("div", null, /*#__PURE__*/React.createElement("h2", {
    className: "pc-h2",
    style: {
      margin: 0,
      color: "#fff"
    }
  }, "\xBFListo para resultados medibles?"), /*#__PURE__*/React.createElement("p", {
    className: "pc-body-lg",
    style: {
      margin: "8px 0 0",
      color: "rgba(255,255,255,.92)"
    }
  }, "En 48 horas armamos contigo un plan integral.")), /*#__PURE__*/React.createElement("button", {
    className: "pc-btn pc-btn--white pc-btn--lg",
    onClick: onCta
  }, "Hablemos de tu negocio")), /*#__PURE__*/React.createElement("div", {
    className: "pc-cta-band__slogan"
  }, "Aliados en tu transformaci\xF3n."));
}
Object.assign(window, {
  PCHero,
  PCPillars,
  PCServices,
  PCCases,
  PCCTABand
});
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/website/components/Sections.jsx", error: String((e && e.message) || e) }); }

})();
