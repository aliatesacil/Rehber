(function(){var K='rehber-poc82-';function get(k){try{return localStorage.getItem(K+k)}catch(e){return null}}function set(k,v){try{localStorage.setItem(K+k,v)}catch(e){}}
document.querySelectorAll('input[data-step]').forEach(function(c){var id=c.dataset.step,a=document.querySelector('.toc a[data-go="'+id+'"]');function mark(){if(a)a.classList.toggle('ok',c.checked)}
if(get(id)==='1')c.checked=true;mark();c.addEventListener('change',function(){set(id,c.checked?'1':'0');mark()})})})();
