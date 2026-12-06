/* UI Kit — ProContacto website : contact form */

function PCContactForm({ onSent }) {
  const [state, setState] = React.useState({ nombre:"", email:"", empresa:"", tel:"", mensaje:"" });
  const [sent, setSent] = React.useState(false);
  const set = (k) => (e) => setState({ ...state, [k]: e.target.value });
  const submit = (e) => {
    e.preventDefault();
    setSent(true);
    onSent && onSent(state);
  };
  if (sent) {
    return (
      <div className="pc-form pc-form--sent">
        <div className="pc-form__check"><i data-lucide="check"></i></div>
        <h3 className="pc-h3" style={{margin:0}}>Recibimos tu mensaje, {state.nombre.split(" ")[0] || "gracias"}.</h3>
        <p className="pc-body" style={{color:"rgba(255,255,255,.75)"}}>
          Un consultor de ProContacto te contactará en menos de 24 horas hábiles.
        </p>
        <p className="pc-overline" style={{color:"#99CCFF"}}>Aliados en tu transformación.</p>
      </div>
    );
  }
  return (
    <form className="pc-form" onSubmit={submit}>
      <div className="pc-form__row">
        <label>Nombre completo
          <input value={state.nombre} onChange={set("nombre")} placeholder="María Solís" required/>
        </label>
        <label>Empresa
          <input value={state.empresa} onChange={set("empresa")} placeholder="Tu empresa" required/>
        </label>
      </div>
      <div className="pc-form__row">
        <label>Email corporativo
          <input type="email" value={state.email} onChange={set("email")} placeholder="maria@empresa.com" required/>
        </label>
        <label>Teléfono
          <input value={state.tel} onChange={set("tel")} placeholder="+52 …"/>
        </label>
      </div>
      <label>Cuéntanos tu reto
        <textarea value={state.mensaje} onChange={set("mensaje")} rows="4" placeholder="¿Qué quieres transformar?" required/>
      </label>
      <button className="pc-btn pc-btn--primary pc-btn--lg" type="submit">Hablemos de tu negocio</button>
      <p className="pc-caption" style={{marginTop:6}}>Te respondemos en menos de 24 horas hábiles.</p>
    </form>
  );
}

Object.assign(window, { PCContactForm });
