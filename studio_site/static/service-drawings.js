const drawings = {
  renewal: {
    structure: [
      'M14 116H204M20 109H200',
      'M29 109V62C29 38 47 22 70 22S111 38 111 62V109M36 109V62C36 42 51 29 70 29S104 42 104 62V109',
      'M111 54L150 36H189V109M111 62L150 44H189M115 109V78Q115 64 127 60Q139 57 139 70V109',
      'M145 109V64Q145 52 158 52H179V109M151 109V65Q151 58 159 58H173V109',
      'M42 109V101H102M111 100L147 91H175M32 122H111',
    ],
    details: [
      'M22 42H35M19 51H31M16 61H30M19 71H29M16 81H30M20 91H30',
      'M38 36L46 43M49 27L54 37M60 23L62 31M80 24L78 31M93 29L88 38M102 38L95 45',
      'M154 36V43M170 36V44M183 44V52M179 62H190M178 72H189M177 82H190M179 92H190',
      'M49 108V75M90 108V75M50 82H89M50 95H89M66 75V108M77 75V108',
    ],
    accent: ['M23 116V121M192 116V121M23 120H192M18 115L27 123M188 115L197 123'],
  },
  facade: {
    structure: [
      'M24 111L100 125L195 109M36 113V42L100 19L182 39V111M100 19V125',
      'M36 48L100 27L182 46M36 67L100 49L182 68M36 87L100 72L182 90M36 105L100 95L182 109',
      'M52 36V110M75 29V117M121 24V121M148 31V116M169 36V112',
      'M43 54L65 47V57L43 63ZM79 43L92 39V50L79 54ZM43 73L65 67V79L43 84ZM79 63L92 60V73L79 76Z',
      'M43 93L65 89V100L43 103ZM79 86L92 83V96L79 98ZM105 40L116 43V55L105 52ZM125 45L142 49V61L125 58Z',
      'M154 52L165 55V67L154 64ZM105 61L116 64V76L105 74ZM125 66L142 70V82L125 79ZM154 73L165 76V88L154 85Z',
      'M105 84L116 86V97L105 96ZM125 89L142 93V104L125 101ZM154 95L165 98V109L154 106Z',
    ],
    details: [
      'M32 43V109M188 39V108M33 39L100 15L185 36M27 117L100 131L199 114',
      'M45 60L63 54M81 51L90 48M45 80L63 75M81 72L90 69M45 99L63 96M81 94L90 92',
      'M126 54L140 57M154 61L165 63M126 75L140 78M154 82L165 84M126 97L140 100M154 103L165 106',
    ],
    accent: ['M25 105L195 109M15 41H26M15 111H26M20 42V110M17 38L23 44M17 108L23 114'],
  },
  interiors: {
    structure: [
      'M29 111V29H191V111M35 111V35H185V111M22 111H198M28 116H192',
      'M44 94V46H78V94M41 94H81M49 89V51H73V89ZM61 51V89M49 70H73',
      'M88 91V82Q88 77 94 77H141Q147 77 147 82V91M88 91H86Q82 91 82 95V105Q82 107 85 107H150Q153 107 153 105V95Q153 91 149 91H147M88 91V101H147V91M89 107V111M146 107V111',
      'M88 95H147M117 78V95M108 35V52M132 35V52M108 52Q120 60 132 52M113 55Q120 57 127 55',
      'M158 111V47H176V111M158 66H176M158 82H176M158 97H176M159 104H175',
      'M102 116C102 113 110 111 120 111S138 113 138 116S130 121 120 121S102 119 102 116ZM108 119V124M132 119V124',
    ],
    details: [
      'M29 34L34 29M29 40L35 34M185 36L191 30M185 42L191 36M36 107H78M177 107H185',
      'M51 63L58 56M64 63L70 57M51 81L58 74M64 82L70 76',
      'M161 65V55H164V65M167 65V58H170V65M161 81V74H167V81M163 96H172',
      'M77 118L70 129H161L153 118M79 121L77 126H154L151 121',
    ],
    accent: ['M29 23V15M191 23V15M29 19H191M26 16L32 22M188 16L194 22'],
  },
  'floor-plan': {
    structure: [
      'M29 25H191V114H29V25ZM34 30H186V109H34V30Z',
      'M82 30V68H34M86 30V62M86 83V109M34 72H59M74 72H83M83 85V109',
      'M130 30V54M134 30V54M109 54H157M174 54H186M109 58H151M175 58H186M109 54V84H134V109M113 58V80H138V109',
      'M86 82H101M86 87H101M101 83V109M70 113H87M190 70V89',
      'M58 72V87Q74 87 74 72M86 62H99Q99 77 86 77M157 54V38Q173 39 174 54M190 70H174Q174 86 190 89',
      'M43 38H69V59H43ZM43 43H69M142 66H177V98H142ZM147 71H171V82H147Z',
    ],
    details: [
      'M40 24H70M140 24H177M43 114H62M145 114H175M29 43V59M29 83V99',
      'M41 93H65V103H41ZM116 35H125V47H116ZM54 40V55M150 91H170M155 73V82M163 73V82',
      'M91 93H98M91 97H98M91 101H98M90 104H98M142 102H177',
    ],
    accent: ['M29 18V10M191 18V10M29 13H191M25 10L33 16M187 10L195 16M17 24H24M17 114H24M20 24V114'],
  },
  villa: {
    structure: [
      'M23 114L194 114M39 105V68L84 51V100M84 51H170L195 60V101M84 60L171 59L195 68',
      'M30 67L83 45H171L199 56V63L170 53H84L30 74Z',
      'M48 99V70L61 65V96M69 94V62L82 57V91M86 68H169V100H86ZM104 68V100M125 68V100M147 68V100',
      'M169 65L187 72V99L169 100M178 71V99M34 105L84 100H198M24 109L84 103H198',
      'M98 100L86 114M113 100L104 114M147 100L154 114M164 100L175 114',
      'M105 28H150L173 39L129 42L105 35ZM105 35V45M129 42V45M150 42V45',
    ],
    details: [
      'M33 72V104M94 68V99M116 68V100M135 68V100M157 68V100M191 72V100',
      'M10 92L23 88L39 91M176 25L191 27L203 33M176 27L169 31M19 112L35 110',
      'M26 118H199M55 103V100M62 101V98M71 99V95',
    ],
    accent: ['M36 121H169L190 116M42 125H154L175 121M92 42L169 42'],
  },
  consultation: {
    structure: [
      'M34 24H127L156 52V116H34ZM127 24V53H156',
      'M49 42H113M49 53H96M49 64H111M49 75H76',
      'M49 98H82V87H103V105H49ZM60 99V104M70 96V104M84 90V104M96 90V104',
      'M165 85L192 61L200 68L173 93L161 96ZM165 85L173 93M189 64L197 71',
      'M114 97L126 105L142 83M164 110L173 103L182 111L173 118Z',
    ],
    details: [
      'M28 30H22V121H145M38 29H122M116 32V54H146',
      'M48 41L51 43M48 52L51 54M48 63L51 65M48 74L51 76',
      'M171 42H195M171 49H188M171 56H181M67 82L86 82',
    ],
    accent: ['M112 96C112 86 120 78 131 78S150 86 150 96S142 114 131 114S112 106 112 96Z'],
  },
  landscape: {
    structure: [
      'M25 27H194V112H25ZM30 32H189V107H30Z',
      'M94 32V65C94 77 105 82 116 82H141C160 82 166 96 167 107M109 32V64C109 68 113 70 120 70H141C158 70 178 79 181 107',
      'M50 37C57 34 62 39 65 43C73 45 75 53 70 59C69 68 61 72 54 70C46 74 37 69 37 61C30 56 34 46 41 43C43 38 46 37 50 37Z',
      'M148 38C156 33 161 39 165 43C174 43 178 51 174 58C176 66 168 72 160 69C153 74 143 70 141 62C134 58 135 51 141 46C142 42 145 39 148 38Z',
      'M42 82H77V100H42ZM46 86H73V96H46ZM48 91H71M117 88H147V104H117Z',
    ],
    details: [
      'M51 51L61 44M52 54L65 57M52 54L57 64M52 54L43 61M52 54L43 46M158 54L164 46M158 54L169 58M158 54L154 44M158 54L150 62M158 54L145 51',
      'M54 54h.1M158 54h.1M94 44H107M94 54H107M96 65L109 61M104 74L114 68M119 81V71M130 81V71M143 81V71M154 84L159 75M161 92L172 87M165 101L178 97',
      'M121 92H142M121 96H142M121 100H142M81 91H89M86 84V98M36 76H81',
    ],
    accent: ['M23 117H195M24 113L27 120M191 113L195 120M203 41V25L197 32M203 25L209 32'],
  },
  portfolio: {
    structure: [
      'M49 36H169V111H49ZM57 44H161V101H57Z',
      'M65 92L82 88L82 67L114 55L150 66V90L116 98Z',
      'M82 67L114 77L150 66M114 77V96M91 73V89M102 76V91M122 76V93M134 72V91',
      'M91 66L114 61L138 67L114 73ZM83 86L114 93L149 85',
    ],
    details: [
      'M39 30L153 20L154 28M39 30L45 105M58 117L177 117L177 46',
      'M62 51H74M62 55H71M140 48H154M145 52H154M146 95H156',
      'M33 89V108M24 98H41M185 42V61M177 51H194M185 92V111M177 101H194',
    ],
    accent: ['M66 122H160M161 118L168 122L161 126M65 92L116 98L152 90'],
  },
};

const drawingLayers = [
  {key:'details', color:'#647b8c', weight:.74, start:.18},
  {key:'structure', color:'#283d53', weight:1.33, start:0},
  {key:'accent', color:'#9a663b', weight:.92, start:.34},
];
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const compactMotion = window.matchMedia('(max-width: 760px), (pointer: coarse)');
const lengthProbe = document.createElementNS('http://www.w3.org/2000/svg', 'path');
const animations = new WeakMap();
const canObserve = 'IntersectionObserver' in window;
const revealOnView = canObserve ? new IntersectionObserver(entries => {
  for (const entry of entries) {
    if (!entry.isIntersecting) continue;
    animations.get(entry.target)();
    revealOnView.unobserve(entry.target);
  }
}, {threshold:.55}) : null;
const initializeOnApproach = canObserve ? new IntersectionObserver(entries => {
  for (const entry of entries) {
    if (!entry.isIntersecting) continue;
    initializeOnApproach.unobserve(entry.target);
    initializeDrawing(entry.target);
  }
}, {rootMargin:'180px 0px'}) : null;

function initializeDrawing(canvas) {
  const drawing = drawings[canvas.dataset.serviceDrawing];
  const card = canvas.closest('.service-card');
  const context = canvas.getContext('2d');
  if (!context || !drawing) return;

  const drawingWidth = 220;
  const drawingHeight = 140;
  if (card) {
    const density = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.max(drawingWidth, Math.round(canvas.getBoundingClientRect().width * density));
    canvas.height = Math.round(canvas.width * drawingHeight / drawingWidth);
  }
  const canTrace = card && typeof lengthProbe.getTotalLength === 'function';
  const layers = drawingLayers.map(layer => ({
    ...layer,
    paths: drawing[layer.key].map(source => ({source, path:new Path2D(source), length:0})),
  }));

  context.setTransform(canvas.width / drawingWidth, 0, 0, canvas.height / drawingHeight, 0, 0);
  context.lineJoin = 'round';
  context.lineCap = 'round';

  function paint(progress = 1) {
    context.clearRect(0, 0, drawingWidth, drawingHeight);
    for (const layer of layers) {
      const reveal = (progress - layer.start) / (1 - layer.start);
      if (reveal <= 0) continue;
      context.strokeStyle = layer.color;
      context.lineWidth = layer.weight;
      for (const {path, length} of layer.paths) {
        if (reveal < 1 && length > 0) {
          context.setLineDash([length, length]);
          context.lineDashOffset = length * (1 - reveal);
        } else {
          context.setLineDash([]);
        }
        context.stroke(path);
      }
    }
  }

  paint();
  canvas.closest('[data-service-art]').hidden = false;
  if (!canTrace) return;

  let frame = 0;
  let lengthsMeasured = false;
  function play() {
    if (frame || reducedMotion.matches) return;

    if (!lengthsMeasured) {
      for (const layer of layers) {
        for (const stroke of layer.paths) {
          lengthProbe.setAttribute('d', stroke.source);
          stroke.length = Math.max(1, lengthProbe.getTotalLength());
        }
      }
      lengthsMeasured = true;
    }

    const duration = compactMotion.matches ? 680 : 980;
    const paintInterval = compactMotion.matches ? 30 : 0;
    let start;
    let lastPaint = -Infinity;
    function trace(now) {
      start ??= now;
      const elapsed = Math.min((now - start) / duration, 1);
      if (elapsed === 1 || reducedMotion.matches) {
        frame = 0;
        paint();
        return;
      }
      if (now - lastPaint >= paintInterval) {
        paint(1 - .88 * (1 - elapsed) ** 2);
        lastPaint = now;
      }
      frame = requestAnimationFrame(trace);
    }
    frame = requestAnimationFrame(trace);
  }

  animations.set(card, play);
  revealOnView?.observe(card);
  card.addEventListener('pointerenter', event => {
    if (event.pointerType !== 'touch') play();
  });
  const trigger = card.querySelector('summary') || card;
  trigger.addEventListener('focus', play);
}

for (const canvas of document.querySelectorAll('[data-service-drawing]')) {
  if (initializeOnApproach && canvas.closest('.service-card')) {
    initializeOnApproach.observe(canvas);
  } else {
    initializeDrawing(canvas);
  }
}
