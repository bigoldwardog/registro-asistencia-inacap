(() => {
    const grupos = [...document.querySelectorAll('[data-perfil-multiple]')];
    function actualizar(grupo) {
        const cantidad = grupo.querySelectorAll('input:checked').length;
        grupo.querySelector('[data-seleccion-resumen]').textContent = cantidad ? `(${cantidad} seleccionadas)` : '(selecciona una o más)';
        if(cantidad) grupo.querySelector('.perfil-seleccion-error').hidden = true;
    }
    function validar(formulario) {
        let primero = null;
        for(const grupo of grupos.filter(g=>g.closest('form')===formulario)) {
            const vacio = !grupo.querySelector('input:checked');
            grupo.querySelector('.perfil-seleccion-error').hidden = !vacio;
            if(vacio) { grupo.open = true; primero ||= grupo; }
        }
        if(primero) primero.querySelector('summary').focus();
        return !primero;
    }
    grupos.forEach(grupo=>{actualizar(grupo);grupo.addEventListener('change',()=>actualizar(grupo));});
    document.addEventListener('submit',e=>{if(!validar(e.target))e.preventDefault();},true);
    document.getElementById('solicitar-guardar')?.addEventListener('click',e=>{if(!validar(e.target.closest('form'))){e.preventDefault();e.stopImmediatePropagation();}},true);
    document.addEventListener('click',e=>grupos.forEach(g=>{if(!g.contains(e.target))g.open=false;}));
    document.addEventListener('keydown',e=>{if(e.key==='Escape')grupos.forEach(g=>g.open=false);});
    window.actualizarOrganizacionPerfil = ()=>grupos.forEach(actualizar);
})();
