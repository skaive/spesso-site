/* Catálogo dos pratos para as páginas de escolha dos eventos (confraria, bodas…).
   Textos do cardápio Spesso Cucina (setembro/2026): nome em italiano, descrição,
   Origem, Sabores e Aromas. Fotos oficiais do bucket `cardapio` do Skaive.
   Prato sem foto de verdade fica sem foto (não usamos ilustração no lugar).
   03/12: carpaccio, sobrecoxa, fettuccine e gnocchi com as fotos que o Renato mandou. */
window.PRATOS_SPESSO = {
  'bruschette': {
    it:'Tris di Bruschette', pt:'Trio de bruschettas', veg:true,
    d:'Três bruschettas: a tradicional de tomate, a de funghi e a de caponata.',
    origem:'Toscana',
    sabores:'Contrastantes, com o frescor do tomate, a profundidade dos cogumelos e o adocicado da caponata.',
    aromas:'Manjericão, azeite de oliva extravirgem e pão rústico grelhado.',
    foto:'tris-bruschette.jpg', pos:'50% 72%'
  },
  'carpaccio': {
    it:'Carpaccio di Manzo', pt:'Carpaccio de carne',
    d:'Finas lâminas de carne bovina servidas com molho da casa, Grana Padano e folhas frescas.',
    origem:'Piemonte',
    sabores:'Delicado e equilibrado, combinando a suavidade da carne com notas salgadas e levemente ácidas.',
    aromas:'Azeite extravirgem, alcaparras e ervas frescas.',
    foto:'carpaccio-manzo.jpg', pos:'50% 50%'
  },
  'risotto-gamberi': {
    it:'Risotto ai Gamberi con Peperoncino', pt:'Risoto de camarão com pimenta',
    d:'Arroz arbório com camarões salteados, pimenta dedo-de-moça e um toque de vinho branco.',
    origem:'Calábria',
    sabores:'Cremoso e levemente picante, com harmonia entre o dulçor do camarão e a acidez do vinho.',
    aromas:'Marinhos e especiados, com notas de manteiga e ervas frescas.',
    foto:'risotto-gamberi.jpg', pos:'50% 68%'
  },
  'fettuccine-fiorentina': {
    it:'Fettuccine alla Fiorentina', pt:'Fettuccine à fiorentina',
    d:'Fettuccine com molho roti, iscas de filé mignon e espinafre.',
    origem:'Toscana',
    sabores:'Equilibrado e suculento, com a maciez do filé mignon e o frescor do espinafre.',
    aromas:'Fundo de carne rico, com notas herbais e amanteigadas.',
    foto:'fettuccine-fiorentina-2.jpg', pos:'50% 55%'
  },
  'sobrecoxa-tartufata': {
    it:'Sobrecoxa Tartufata con Insalata di Pere', pt:'Sobrecoxa trufada com salada de pera',
    d:'Sobrecoxa de frango trufada com muçarela, acompanhada de salada de folhas, rúcula, pera, gorgonzola e nozes.',
    origem:'Piemonte & Lombardia',
    sabores:'Agridoce marcante: o amargor das folhas com o dulçor da pera e o gorgonzola.',
    aromas:'Frutado e intenso, com notas de nozes tostadas e queijo azul.',
    foto:'sobrecoxa-tartufata.jpg', pos:'50% 55%'
  },
  'nhoque-fortuna': {
    it:'Gnocchi della Fortuna', pt:'Nhoque della Fortuna',
    d:'Nhoque da casa com linguiça, mix de cogumelos e tomates pelati.',
    origem:'Piemonte',
    sabores:'Intenso e reconfortante, combinando a rusticidade da linguiça com a cremosidade do molho.',
    aromas:'Cogumelos selvagens, vinho tinto e especiarias.',
    foto:'gnocchi-fortuna-2.jpg', pos:'50% 62%'
  },
  'tiramisu': {
    it:'Tiramisù Tradizionale', pt:'Tiramisù tradicional',
    d:'O clássico italiano: camadas de creme e biscoito embebido em café, com cacau por cima.',
    origem:'Veneto',
    foto:'tiramisu.jpg', pos:'50% 45%'
  },
  'panna-cotta': {
    it:'Panna Cotta ai Frutti di Bosco', pt:'Panna cotta com frutas do bosque',
    d:'Creme cozido delicado, servido com calda de frutas do bosque.',
    origem:'Piemonte',
    foto:'panna-cotta.jpg', pos:'50% 58%'
  }
};
/* mesmos pratos, com o código usado nas Bodas */
window.PRATOS_SPESSO['risotto-camarao'] = window.PRATOS_SPESSO['risotto-gamberi'];
window.PRATOS_SPESSO['salada-pera-sobrecoxa'] = window.PRATOS_SPESSO['sobrecoxa-tartufata'];

/* card do prato: foto grande, nome em italiano, nome em português, descrição, origem/sabores/aromas */
window.cardPrato = function (id, P, sel, base) {
  const esc = s => String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;');
  return `<button class="op prato ${sel ? 'sel' : ''}" role="radio" aria-checked="${!!sel}" data-id="${id}">
    ${P.foto ? `<span class="foto"><img src="${base}${P.foto}" alt="${esc(P.it)}" loading="lazy" style="object-position:${P.pos || '50% 50%'}"/></span>`
             : `<span class="foto vazia"><span class="mono">S</span><span class="sf">foto em breve</span></span>`}
    <span class="corpo">
      <span class="marca-sel" aria-hidden="true"></span>
      <span class="n">${esc(P.it)}</span>
      <span class="pt">${esc(P.pt)}${P.veg ? ' · <em>vegetariano</em>' : ''}</span>
      <span class="d">${esc(P.d)}</span>
      ${P.legenda ? `<span class="leg">${esc(P.legenda)}</span>` : ''}
      <span class="ficha">
        ${P.origem ? `<span><b>Origem</b>${esc(P.origem)}</span>` : ''}
        ${P.sabores ? `<span><b>Sabores</b>${esc(P.sabores)}</span>` : ''}
        ${P.aromas ? `<span><b>Aromas</b>${esc(P.aromas)}</span>` : ''}
      </span>
    </span></button>`;
};
