(function(){
  var flow={
    receive:{step:'PROCESS 01 / INBOUND',title:'Terima dan verifikasi.',copy:'Cocokkan dokumen, identitas item, kuantitas, dan kondisi barang sebelum transaksi penerimaan dicatat.'},
    store:{step:'PROCESS 02 / STORAGE CONTROL',title:'Tempatkan dan telusuri.',copy:'Tentukan lokasi simpan, jaga identitas item, dan perbarui saldo agar barang mudah ditemukan serta dikendalikan.'},
    issue:{step:'PROCESS 03 / OUTBOUND',title:'Keluarkan sesuai permintaan.',copy:'Verifikasi kebutuhan dan otorisasi, catat kuantitas keluar, lalu pastikan saldo akhir sesuai dengan pergerakan fisik.'}
  };
  var flowButtons=document.querySelectorAll('[data-flow]');
  flowButtons.forEach(function(button){button.addEventListener('click',function(){
    var key=button.getAttribute('data-flow'),data=flow[key];if(!data)return;
    flowButtons.forEach(function(b){var active=b===button;b.classList.toggle('selected',active);b.setAttribute('aria-pressed',active?'true':'false')});
    document.getElementById('flow-step').textContent=data.step;
    document.getElementById('flow-title').textContent=data.title;
    document.getElementById('flow-copy').textContent=data.copy;
  })});
  var balance=240;
  var balanceNode=document.getElementById('balance'),qtyNode=document.getElementById('movement-qty'),typeNode=document.getElementById('movement-type'),feedback=document.getElementById('movement-feedback');
  document.getElementById('apply-movement').addEventListener('click',function(){
    var qty=Number(qtyNode.value);
    if(!Number.isFinite(qty)||qty<=0||!Number.isInteger(qty)){feedback.textContent='Masukkan kuantitas bilangan bulat lebih dari nol.';return}
    if(typeNode.value==='out'&&qty>balance){feedback.textContent='Stok simulasi tidak mencukupi untuk transaksi keluar.';return}
    balance+=typeNode.value==='in'?qty:-qty;
    balanceNode.innerHTML=balance.toLocaleString('id-ID')+' <small>PCS</small>';
    feedback.textContent=(typeNode.value==='in'?'Penerimaan':'Pengeluaran')+' '+qty+' PCS berhasil disimulasikan. Saldo sesi diperbarui.';
  });
  var search=document.getElementById('inventory-search'),filter=document.getElementById('inventory-filter'),rows=Array.from(document.querySelectorAll('#inventory-body tr')),count=document.getElementById('visible-count');
  function filterRows(){var q=search.value.toLowerCase().trim(),status=filter.value,shown=0;rows.forEach(function(row){var matchText=row.textContent.toLowerCase().includes(q),matchStatus=status==='all'||row.dataset.status===status,visible=matchText&&matchStatus;row.hidden=!visible;if(visible)shown++});count.textContent='Showing '+shown+' of '+rows.length+' sample records'}
  search.addEventListener('input',filterRows);filter.addEventListener('change',filterRows);
  var daily=document.getElementById('daily-use'),lead=document.getElementById('lead-time'),safety=document.getElementById('safety-stock'),result=document.getElementById('rop-result'),explain=document.getElementById('rop-explain');
  function calculate(){var d=Number(daily.value),l=Number(lead.value),s=Number(safety.value);if([d,l,s].some(function(v){return !Number.isFinite(v)||v<0})){result.textContent='—';explain.textContent='Masukkan angka nol atau lebih pada seluruh kolom.';return}var rop=Math.ceil(d*l+s);result.innerHTML=rop.toLocaleString('id-ID')+' <small>UNIT</small>';explain.textContent='Pesan ulang saat stok tersedia mencapai '+rop.toLocaleString('id-ID')+' unit.'}
  [daily,lead,safety].forEach(function(input){input.addEventListener('input',calculate)});
})();