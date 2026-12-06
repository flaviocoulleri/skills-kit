/* UI Kit — ProContacto website : hero & content blocks */

function PCHero({ onCta }) {
  return (
    <section className="pc-hero">
      <div className="pc-hero__glow" />
      <div className="pc-hero__inner">
        <div className="pc-overline" style={{color:"#99CCFF"}}>Soluciones tecnológicas integrales</div>
        <h1 className="pc-hero__title">
          Aliados en tu<br/>transformación.
        </h1>
        <p className="pc-hero__sub">
          Diseñamos e implementamos soluciones tecnológicas adaptadas a tu negocio
          para que tu equipo las adopte y tus resultados sean medibles.
        </p>
        <div className="pc-hero__ctas">
          <button className="pc-btn pc-btn--primary pc-btn--lg" onClick={onCta}>Hablemos de tu negocio</button>
          <a href="#servicios" className="pc-btn pc-btn--ghost pc-btn--lg">Ver servicios →</a>
        </div>
        <div className="pc-hero__partners">
          <span className="pc-overline" style={{color:"rgba(255,255,255,.45)"}}>Aliados</span>
          <span className="pc-partner">Salesforce Partner</span>
          <span className="pc-partner">AWS</span>
          <span className="pc-partner">HubSpot</span>
          <span className="pc-partner">Genesys</span>
        </div>
      </div>
    </section>
  );
}

function PCPillars() {
  const data = [
    { n: "01", t: "Integral", d: "Cubre todo el ciclo: consultoría, implementación, software, IA y comercial." },
    { n: "02", t: "Personalizado", d: "Sin paquetes estándar. Cada solución se adapta al negocio del cliente." },
    { n: "03", t: "Certificado", d: "Equipo con certificaciones, experiencia LATAM y trayectoria probada." },
    { n: "04", t: "Tecnología", d: "Aliados con las mejores tecnologías del mercado, agnóstico de herramienta." },
  ];
  return (
    <section className="pc-section">
      <div className="pc-section__head">
        <span className="pc-overline">¿Por qué ProContacto?</span>
        <h2 className="pc-h2">Servicio integral, ejecutado por un equipo certificado.</h2>
      </div>
      <div className="pc-pillars">
        {data.map(p => (
          <div className="pc-pillar" key={p.n}>
            <div className="pc-pillar__num">{p.n}</div>
            <div className="pc-pillar__name">{p.t}</div>
            <div className="pc-pillar__desc">{p.d}</div>
          </div>
        ))}
      </div>
    </section>
  );
}

function PCServices() {
  const data = [
    { i: "compass", t: "Consultoría", d: "Diagnóstico, roadmap y arquitectura de soluciones." },
    { i: "cloud-cog", t: "Salesforce", d: "Sales Cloud, Service Cloud, Marketing Cloud, Data Cloud." },
    { i: "code-2", t: "Software Factory", d: "Desarrollo a medida, integraciones y portales." },
    { i: "sparkles", t: "Integración de IA", d: "Agentes, modelos y procesos automatizados." },
    { i: "trending-up", t: "Habilitación comercial", d: "Capacitación y adopción de tu equipo de ventas." },
    { i: "shield-check", t: "Continuidad", d: "Soporte, gobernanza y evolución continua." },
  ];
  return (
    <section className="pc-section pc-section--alt" id="servicios">
      <div className="pc-section__head">
        <span className="pc-overline">Servicios</span>
        <h2 className="pc-h2">Un solo socio para tu transformación digital.</h2>
      </div>
      <div className="pc-services">
        {data.map(s => (
          <article className="pc-service" key={s.t}>
            <div className="pc-service__icon"><i data-lucide={s.i}></i></div>
            <h3 className="pc-h3" style={{margin:0}}>{s.t}</h3>
            <p className="pc-body-sm" style={{color:"rgba(255,255,255,.7)", margin:0}}>{s.d}</p>
            <a href="#" className="pc-link">Saber más →</a>
          </article>
        ))}
      </div>
    </section>
  );
}

function PCCases() {
  const data = [
    { tag: "Salesforce · Banca", h: "+38% en pipeline", d: "Una financiera regional unificó 4 fuentes de leads y automatizó la asignación al equipo comercial." },
    { tag: "Software Factory · Retail", h: "−52% en tiempo de cierre", d: "Portal B2B con catálogo, cotización y firma electrónica integrados al ERP." },
    { tag: "IA · Servicios", h: "+24 NPS", d: "Asistente conversacional para atención posventa, integrado a Service Cloud." },
  ];
  return (
    <section className="pc-section" id="casos">
      <div className="pc-section__head">
        <span className="pc-overline">Casos de éxito</span>
        <h2 className="pc-h2">Resultados medibles, no promesas.</h2>
      </div>
      <div className="pc-cases">
        {data.map((c,i)=>(
          <article className="pc-case" key={i}>
            <div className="pc-overline" style={{color:"#99CCFF"}}>{c.tag}</div>
            <div className="pc-case__h">{c.h}</div>
            <p className="pc-body-sm" style={{color:"rgba(255,255,255,.75)", margin:0}}>{c.d}</p>
            <a href="#" className="pc-link">Ver caso →</a>
          </article>
        ))}
      </div>
    </section>
  );
}

function PCCTABand({ onCta }) {
  return (
    <section className="pc-cta-band">
      <div className="pc-cta-band__inner">
        <div>
          <h2 className="pc-h2" style={{margin:0, color:"#fff"}}>¿Listo para resultados medibles?</h2>
          <p className="pc-body-lg" style={{margin:"8px 0 0", color:"rgba(255,255,255,.92)"}}>
            En 48 horas armamos contigo un plan integral.
          </p>
        </div>
        <button className="pc-btn pc-btn--white pc-btn--lg" onClick={onCta}>Hablemos de tu negocio</button>
      </div>
      <div className="pc-cta-band__slogan">Aliados en tu transformación.</div>
    </section>
  );
}

Object.assign(window, { PCHero, PCPillars, PCServices, PCCases, PCCTABand });
