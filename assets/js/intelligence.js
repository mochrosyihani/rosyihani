(function(){
  var root=document.querySelector('[data-twin-console]');
  if(!root)return;
  var views={
    inbound:{
      step:'PROCESS 01 / RECEIVING',
      title:'Penerimaan yang terkendali.',
      copy:'Barang diterima, diperiksa, dan dicatat agar jumlah serta identitas material sesuai dengan dokumen penerimaan.'
    },
    storage:{
      step:'PROCESS 02 / STORAGE & CONTROL',
      title:'Penyimpanan yang mudah ditelusuri.',
      copy:'Barang ditempatkan pada lokasi yang jelas. Data stok, identitas item, dan posisi penyimpanan membantu proses pencarian serta pengendalian persediaan.'
    },
    outbound:{
      step:'PROCESS 03 / ISSUE & DISPATCH',
      title:'Pengeluaran berdasarkan kebutuhan.',
      copy:'Permintaan diverifikasi sebelum barang dikeluarkan. Pencatatan transaksi menjaga saldo persediaan dan riwayat pergerakan tetap tertib.'
    }
  };
  var tabs=root.querySelectorAll('[data-twin]');
  var step=root.querySelector('[data-twin-step]');
  var title=root.querySelector('[data-twin-title]');
  var copy=root.querySelector('[data-twin-copy]');
  function activate(key){
    var data=views[key];
    if(!data)return;
    tabs.forEach(function(tab){
      var active=tab.getAttribute('data-twin')===key;
      tab.classList.toggle('aktif',active);
      tab.setAttribute('aria-pressed',active?'true':'false');
    });
    step.textContent=data.step;
    title.textContent=data.title;
    copy.textContent=data.copy;
    root.setAttribute('data-active-view',key);
  }
  tabs.forEach(function(tab){
    tab.addEventListener('click',function(){activate(tab.getAttribute('data-twin'))});
  });
  activate('inbound');
})();