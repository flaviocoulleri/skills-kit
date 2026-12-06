/* UI Kit — ProContacto website
   Components share global scope; load AFTER react + babel + colors_and_type.css */

/* === NavBar ============================================================= */
function PCNavBar({ active = "home", onNavigate }) {
  const items = [
    { id: "home",    label: "Inicio" },
    { id: "servicios", label: "Servicios" },
    { id: "casos",   label: "Casos" },
    { id: "nosotros", label: "Nosotros" },
    { id: "contacto", label: "Contacto" },
  ];
  return (
    <header className="pc-nav">
      <a href="#" className="pc-nav__brand" onClick={(e)=>{e.preventDefault(); onNavigate && onNavigate("home")}}>
        <img src="../../assets/logo/logo_white.png" alt="ProContacto" />
      </a>
      <nav className="pc-nav__items">
        {items.map(i => (
          <a key={i.id} href="#"
             className={"pc-nav__item " + (i.id === active ? "is-active" : "")}
             onClick={(e)=>{e.preventDefault(); onNavigate && onNavigate(i.id)}}>{i.label}</a>
        ))}
      </nav>
      <a href="#" className="pc-btn pc-btn--primary pc-btn--sm" onClick={(e)=>{e.preventDefault(); onNavigate && onNavigate("contacto")}}>
        Hablemos de tu negocio
      </a>
    </header>
  );
}

/* === Footer ============================================================= */
function PCFooter() {
  return (
    <footer className="pc-footer">
      <div className="pc-footer__grid">
        <div className="pc-footer__brand">
          <img src="../../assets/logo/logo_white.png" alt="ProContacto" />
          <p className="pc-anclaje" style={{marginTop: 8}}>Soluciones tecnológicas integrales</p>
          <p className="pc-footer__slogan">Aliados en tu transformación.</p>
        </div>
        <div>
          <div className="pc-footer__h">Servicios</div>
          <ul>
            <li>Consultoría estratégica</li>
            <li>Salesforce Implementation</li>
            <li>Software Factory</li>
            <li>Integración de IA</li>
            <li>Habilitación comercial</li>
          </ul>
        </div>
        <div>
          <div className="pc-footer__h">Compañía</div>
          <ul>
            <li>Nosotros</li>
            <li>Casos de éxito</li>
            <li>Aliados</li>
            <li>Carreras</li>
          </ul>
        </div>
        <div>
          <div className="pc-footer__h">Oficinas</div>
          <ul>
            <li>Ciudad de México · MX</li>
            <li>Buenos Aires · AR</li>
            <li>Bogotá · CO</li>
          </ul>
          <a href="#" className="pc-btn pc-btn--secondary pc-btn--sm" style={{marginTop:14}}>Hablemos de tu negocio</a>
        </div>
      </div>
      <div className="pc-footer__legal">
        <span>© 2026 ProContacto. Todos los derechos reservados.</span>
        <span>Privacidad · Términos · Cookies</span>
      </div>
    </footer>
  );
}

Object.assign(window, { PCNavBar, PCFooter });
