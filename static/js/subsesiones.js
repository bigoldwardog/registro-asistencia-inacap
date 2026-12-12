(() => {
    const make = (tag, text, cls) => { const el=document.createElement(tag); if(text)el.textContent=text; if(cls)el.className=cls; return el; };
    const fecha = value => value ? new Date(value).toLocaleString('es-CL',{timeZone:'America/Santiago',dateStyle:'short',timeStyle:'short',hour12:true}) : '—';
    const estados={PROGRAMADA:'Programada',ABIERTA:'En curso',CERRADA:'Cerrada'};
    function fila(sub,index) {
        const card=make('div',null,'subsesion-fila');
        const header=make('div',null,'subsesion-cabecera');
        const title=make('strong',`${index+1}. ${sub.nombre}`);
        const state=make('span',estados[sub.estado]||sub.estado,'subsesion-estado');state.dataset.estado=sub.estado;
        header.append(title,state);card.append(header);
        card.append(make('p','Anfitrión: '+(sub.estado==='PROGRAMADA'?(sub.anfitrion_previsto||'Por confirmar al iniciar'):sub.anfitrion)));
        if(sub.plantilla)card.append(make('p',sub.plantilla+(sub.requiere_confirmacion?`. Devoluciones firmadas: ${sub.devoluciones||0}.`:'')));
        if(sub.fecha_inicio)card.append(make('p',`Inicio: ${fecha(sub.fecha_inicio)} · Término: ${fecha(sub.fecha_cierre)}`));
        return card;
    }
    window.mostrarSubsesionesLectura = (container, sesion) => {
        if(!container)return;
        container.replaceChildren();container.hidden=!(sesion.subsesiones||[]).length;
        if(container.hidden)return;
        container.append(make('h3','Subsesiones'),make('p','Lista de asistentes compartida con la actividad principal.'));
        sesion.subsesiones.forEach((sub,i)=>container.append(fila(sub,i)));
    };

    const checkbox=document.getElementById('incluye-subsesiones');
    if(!checkbox)return;
    const creation=document.getElementById('nuevas-subsesiones');
    const block=document.getElementById('subsesiones-campos');
    const addInitial=document.getElementById('agregar-subsesion-inicial');
    const management=document.getElementById('subsesiones-gestion');
    const list=document.getElementById('subsesiones-lista');
    const feedback=document.getElementById('subsesiones-feedback');
    const addForm=document.getElementById('agregar-subsesion-form');
    const dialog=document.getElementById('iniciar-subsesion-dialog');
    const startForm=document.getElementById('iniciar-subsesion-form');
    const canvas=document.getElementById('subsesion-firma');
    const ctx=canvas.getContext('2d');
    let options=window.opcionesSesiones||null, current=null, starting=null, ink=false, drawing=false, busy=false;
    const hosts=(sesion=null)=>{
        const sede=sesion?.sede_id || Number(document.getElementById('new-session-sede')?.value);
        const area=sesion?.area_id || Number(document.getElementById('new-session-area')?.value);
        return (options?.anfitriones||[]).filter(a=>(a.sedes_ids||[a.sede_id]).includes(sede)&&(a.areas_ids||[a.area_id]).includes(area));
    };
    function hostOptions(select, selected='', sesion=null, present=false) {
        select.replaceChildren(new Option(present?'Selecciona el anfitrión presente':'Por confirmar al iniciar',''));
        hosts(sesion).forEach(a=>select.add(new Option(a.nombre,a.id)));
        select.value=String(selected||'');
    }
    function fields(nombre='', anfitrion='', sesion=null, sub={}) {
        const wrapper=make('div',null,'subsesion-campos');
        const name=make('input');name.name='nombre';name.required=true;name.maxLength=200;name.value=nombre;
        const select=make('select');select.name='anfitrion_previsto_id';hostOptions(select,anfitrion,sesion);
        for(const [label,control] of [['Nombre de la subsesión',name],['Anfitrión previsto (opcional)',select]]){
            const l=make('label',label);l.append(control);wrapper.append(l);
        }
        const tipo=make('select');tipo.name='plantilla_id';tipo.add(new Option('Lista compartida, sin firma adicional',''));
        (options?.plantillas||[]).filter(p=>['Entrega de elementos de protección personal','Solicitud de materiales y equipo a Pañol'].includes(p.nombre)).forEach(p=>tipo.add(new Option(p.nombre,p.id)));
        tipo.value=String(sub.plantilla_id||'');
        const label=make('label','Formato de la subsesión');label.append(tipo);wrapper.append(label);
        const extra=make('div',null,'subsesion-plantilla-campos');wrapper.append(extra);
        const update=()=>{
            extra.replaceChildren();
            const plantilla=(options?.plantillas||[]).find(p=>String(p.id)===tipo.value);
            if(!plantilla)return;
            extra.append(make('p',plantilla.nombre==='Entrega de elementos de protección personal'?'La firma de asistencia se conserva. Esta plantilla solicita una segunda firma para confirmar la devolución de EPP desde el mismo QR.':'Comparte la firma de asistencia. El responsable firma al iniciar esta subsesión.'));
            for(const campo of plantilla.campos.filter(c=>c.etapa==='apertura')){
                const control=make(campo.tipo==='texto'?'textarea':'input');control.dataset.subCampo=campo.nombre;control.maxLength=10000;
                if(control.tagName==='INPUT')control.type=({fecha:'date',hora:'time',numero:'number',email:'email'})[campo.tipo]||'text';
                control.required=!!campo.obligatorio;control.value=sub.campos?.[campo.nombre]||'';
                const l=make('label',campo.etiqueta);l.append(control);extra.append(l);
            }
        };
        tipo.addEventListener('change',update);update();
        return wrapper;
    }
    function payload(row){
        return {nombre:row.querySelector('[name="nombre"]').value,anfitrion_previsto_id:row.querySelector('[name="anfitrion_previsto_id"]').value,
            plantilla_id:row.querySelector('[name="plantilla_id"]').value,
            campos:Object.fromEntries([...row.querySelectorAll('[data-sub-campo]')].map(c=>[c.dataset.subCampo,c.value]))};
    }
    function syncCreation() {
        block.hidden=!checkbox.checked;
        creation.querySelectorAll('input,select,textarea').forEach(i=>i.disabled=!checkbox.checked);
        [...creation.children].forEach((row,i)=>row.querySelector('strong').textContent='Subsesión '+(i+1));
        addInitial.disabled=creation.children.length>=30;
    }
    function addRow() {
        if(creation.children.length>=30)return;
        const row=make('div',null,'subsesion-fila');const header=make('div',null,'subsesion-cabecera');
        const remove=make('button','Quitar','secondary-button');remove.type='button';
        remove.addEventListener('click',()=>{row.remove();syncCreation();});
        header.append(make('strong','Subsesión'),remove);row.append(header,fields());creation.append(row);syncCreation();
    }
    checkbox.addEventListener('change',()=>{if(checkbox.checked&&!creation.children.length)addRow();syncCreation();});
    addInitial.addEventListener('click',()=>{addRow();creation.lastElementChild?.querySelector('input').focus();});
    window.subsesionesPayload=()=>({contempla_subsesiones:checkbox.checked,subsesiones:checkbox.checked?[...creation.children].map(payload):[]});
    window.addEventListener('actividad-programada',()=>{checkbox.checked=false;creation.replaceChildren();syncCreation();});
    window.addEventListener('opciones-sesion-cargadas',event=>{
        options=event.detail; addControls();
        creation.querySelectorAll('[name="anfitrion_previsto_id"]').forEach(s=>hostOptions(s,s.value));
        if(current)render(current);
    });
    window.addEventListener('contexto-actividad-cambiado',()=>creation.querySelectorAll('[name="anfitrion_previsto_id"]').forEach(s=>hostOptions(s,s.value)));
    function addControls(){
        const button=addForm.querySelector('button');
        addForm.replaceChildren(fields('','',current),button);
    }
    addControls();
    const csrf=()=>startForm.querySelector('[name="csrfmiddlewaretoken"]').value;
    async function request(id, tail, method, data) {
        const r=await fetch(`/api/sesiones/${id}/subsesiones/${tail}`,{method,headers:{'Content-Type':'application/json','X-CSRFToken':csrf()},...(data?{body:JSON.stringify(data)}:{})});
        const result=await r.json();if(!r.ok)throw Error(result.error||'No se pudo guardar el cambio.');
        return result;
    }
    async function mutate(button,id,tail,method,data) {
        if(busy || !(await discardSessionDraft()))return false;
        busy=true;button.disabled=true;feedback.textContent='';
        try {
            await request(id,tail,method,data);
            if(current?.id===id)await loadSessions(id);
            return true;
        }catch(error){feedback.textContent=error.message;return false;}
        finally{busy=false;button.disabled=false;}
    }
    function clear() {ctx.clearRect(0,0,canvas.width,canvas.height);ink=false;drawing=false;}
    function openStart(sub) {
        starting={id:current.id,sub};clear();startForm.reset();
        document.getElementById('iniciar-subsesion-nombre').textContent=sub.nombre;
        document.getElementById('iniciar-subsesion-feedback').textContent='';
        hostOptions(document.getElementById('subsesion-anfitrion'),sub.anfitrion_previsto_id,current,true);
        dialog.showModal();
    }
    function render(sesion) {
        current=sesion;list.replaceChildren();management.hidden=false;
        const rows=sesion.subsesiones||[], canCreate=!!sesion.permisos.crear && sesion.estado!=='CERRADA';
        document.getElementById('subsesiones-agregar').hidden=!canCreate||rows.length>=30;
        hostOptions(addForm.querySelector('[name="anfitrion_previsto_id"]'),'',sesion);
        if(!rows.length)list.append(make('p','Esta actividad no tiene subsesiones.'));
        rows.forEach((sub,index)=>{
            const card=fila(sub,index),actions=make('div',null,'subsesion-acciones');
            if(sub.estado==='PROGRAMADA'&&canCreate){
                const start=make('button','Iniciar subsesión','primary-button');start.type='button';
                start.disabled=sesion.estado!=='ABIERTA'||rows.slice(0,index).some(r=>r.estado!=='CERRADA');
                start.addEventListener('click',()=>openStart(sub));actions.append(start);
                const edit=make('details'),summary=make('summary','Editar planificación'),form=make('form');
                const controls=fields(sub.nombre,sub.anfitrion_previsto_id,sesion,sub);const save=make('button','Guardar planificación','secondary-button');save.type='submit';
                form.append(controls,save);form.addEventListener('submit',async e=>{e.preventDefault();await mutate(save,sesion.id,sub.id+'/', 'PATCH',payload(form));});
                edit.append(summary,form);card.append(edit);
                const remove=make('button','Eliminar','secondary-button');remove.type='button';remove.addEventListener('click',async()=>{if(confirm(`¿Eliminar la subsesión programada “${sub.nombre}”?`))await mutate(remove,sesion.id,sub.id+'/','DELETE');});actions.append(remove);
            }
            if(sub.estado==='ABIERTA'&&sesion.permisos.cerrar){
                const close=make('button','Cerrar subsesión','primary-button');close.type='button';close.addEventListener('click',async()=>{if(confirm(`¿Cerrar la subsesión “${sub.nombre}”?${sub.requiere_confirmacion?' Después no se podrán añadir firmas de recepción o devolución.':''}`))await mutate(close,sesion.id,sub.id+'/cerrar/','POST',{});});actions.append(close);
            }
            if(sub.plantilla_id&&sesion.permisos.observaciones){
                const plantilla=(options?.plantillas||[]).find(p=>p.id===sub.plantilla_id);
                const campos=(plantilla?.campos||[]).filter(c=>c.etapa==='desarrollo');
                if(campos.length){
                    const details=make('details'),summary=make('summary','Desarrollo y observaciones'),form=make('form');
                    for(const campo of campos){
                        const control=make(campo.tipo==='texto'?'textarea':'input');control.dataset.subCampo=campo.nombre;control.maxLength=10000;
                        if(control.tagName==='INPUT')control.type=campo.tipo==='fecha'?'date':'text';
                        control.value=sub.campos?.[campo.nombre]||'';
                        const label=make('label',campo.etiqueta);label.append(control);form.append(label);
                    }
                    const save=make('button','Guardar observaciones','secondary-button');save.type='submit';form.append(save);
                    form.addEventListener('submit',async e=>{e.preventDefault();await mutate(save,sesion.id,sub.id+'/desarrollo/','POST',{campos:Object.fromEntries([...form.querySelectorAll('[data-sub-campo]')].map(c=>[c.dataset.subCampo,c.value]))});});
                    details.append(summary,form);card.append(details);
                }
            }
            card.append(actions);list.append(card);
        });
    }
    window.addEventListener('sesion-cargada',event=>{if(current?.id!==event.detail.id)feedback.textContent='';render(event.detail);});
    addForm.addEventListener('submit',async event=>{
        event.preventDefault();if(!current)return;
        const button=addForm.querySelector('button');
        if(await mutate(button,current.id,'','POST',payload(addForm))){addForm.reset();hostOptions(addForm.querySelector('[name="anfitrion_previsto_id"]'),'',current); addControls();}
    });
    const point=e=>{const r=canvas.getBoundingClientRect();return[(e.clientX-r.left)*canvas.width/r.width,(e.clientY-r.top)*canvas.height/r.height];};
    canvas.addEventListener('pointerdown',e=>{e.preventDefault();canvas.setPointerCapture(e.pointerId);drawing=true;ctx.beginPath();ctx.moveTo(...point(e));ctx.lineWidth=3;ctx.lineCap='round';ctx.strokeStyle='#111';});
    canvas.addEventListener('pointermove',e=>{if(!drawing)return;e.preventDefault();ctx.lineTo(...point(e));ctx.stroke();ink=true;});
    ['pointerup','pointercancel','lostpointercapture'].forEach(name=>canvas.addEventListener(name,()=>drawing=false));
    document.getElementById('subsesion-limpiar').addEventListener('click',clear);
    document.getElementById('subsesion-anfitrion').addEventListener('change',clear);
    const confirmDiscard=()=>!ink||confirm('Se descartará la firma de esta subsesión que aún no guardaste. ¿Continuar?');
    document.getElementById('subsesion-cancelar').addEventListener('click',()=>{if(!busy&&confirmDiscard()){dialog.close();clear();}});
    dialog.addEventListener('cancel',e=>{if(busy||!confirmDiscard())e.preventDefault();else clear();});
    startForm.addEventListener('submit',async event=>{
        event.preventDefault();if(!starting||busy)return;
        const message=document.getElementById('iniciar-subsesion-feedback');
        if(!ink){message.textContent='El anfitrión debe dibujar su firma antes de iniciar.';return;}
        if(!(await discardSessionDraft()))return;
        const target=starting;const button=document.getElementById('subsesion-confirmar');busy=true;button.disabled=true;message.textContent='';
        try {
            await request(target.id,target.sub.id+'/iniciar/','POST',{anfitrion_id:document.getElementById('subsesion-anfitrion').value,rut:document.getElementById('subsesion-rut').value,firma:canvas.toDataURL('image/png')});
            clear();dialog.close();if(current?.id===target.id)await loadSessions(target.id);
        }catch(error){message.textContent=error.message;}
        finally{busy=false;button.disabled=false;}
    });
    syncCreation();
})();
