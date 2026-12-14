# Bibliotecas de terceiros (ui/vendor)

Arquivos prontos, sem npm: a pasta `ui` já vai inteira para o instalador (`--add-data "ui;ui"` no build.bat), então funcionam offline.

| Arquivo | Biblioteca | Versão | Global | Licença |
|---|---|---|---|---|
| `motion.min.js` | [Motion](https://motion.dev) (versão JS, sem React) | 15.0.2 | `Motion` | MIT (`LICENSE-motion.md`) |
| `three.min.js` | [Three.js](https://threejs.org) | r187 (0.187.0) | `THREE` | MIT (`LICENSE-three.txt`) |
| `gsap/*.min.js` | [GSAP](https://gsap.com) com todos os plugins (ScrollTrigger, SplitText, Flip, Draggable, MorphSVG, DrawSVG, CustomEase, etc.) | 3.15.1 | `gsap` e um global por plugin | [Standard License](https://gsap.com/standard-license) (gratuita, inclusive para uso comercial) |

Ficaram de fora do GSAP o EaselPlugin e o PixiPlugin (precisam do EaselJS/PixiJS) e o CSSRulePlugin (obsoleto).

**Shaders GLSL** não precisam de instalação: escreva o GLSL numa `THREE.ShaderMaterial` (ou direto em WebGL). O WebView2 do app suporta WebGL 2.

O `index.html` carrega a Motion antes dos scripts do app; o Three.js é carregado depois que o app abre (`loadThree()` em `js/fundo3d.js`). Quem usa: `js/animacoes.js` (Motion: transições, barra lateral, janelas, abertura), `js/fundo3d.js` (Three.js: partículas do fundo e brilhos) e `js/fxcampeao.js` (Three.js por cima dos efeitos 2D de cada campeão). Do GSAP o app carrega só o que usa: `gsap.min.js`, `CustomEase`, `DrawSVGPlugin` (brasão da abertura), `SplitText` (letras do título e do nome do campeão) e `Flip` (grade de campeões ao filtrar). Para usar em outra página, inclua antes do script que precisa deles:

```html
<script src="vendor/motion.min.js"></script>
<script src="vendor/three.min.js"></script>
<script src="vendor/gsap/gsap.min.js"></script>
<script src="vendor/gsap/ScrollTrigger.min.js"></script> <!-- e os outros plugins que usar -->
```

```js
// Motion
Motion.animate(".card", { opacity: [0, 1], y: [12, 0] }, { duration: 0.3 });
Motion.inView(".secao", (el) => Motion.animate(el, { opacity: 1 }));

// GSAP (carregue gsap.min.js antes dos plugins)
gsap.registerPlugin(ScrollTrigger, SplitText);
gsap.from(SplitText.create("h1", { type: "chars" }).chars, { opacity: 0, y: 8, stagger: 0.02 });

// Three.js + GLSL
const material = new THREE.ShaderMaterial({
  uniforms: { uTempo: { value: 0 } },
  vertexShader: `void main(){ gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
  fragmentShader: `uniform float uTempo; void main(){ gl_FragColor = vec4(0.8, 0.6, 0.2 + 0.2 * sin(uTempo), 1.0); }`,
});
const renderer = new THREE.WebGLRenderer({ canvas: document.querySelector("#c"), alpha: true });
```

`motion.min.js` é o `dist/motion.js` do pacote npm `motion`. `three.min.js` é o `build/three.module.js` do pacote npm `three`, empacotado como script comum (global `THREE`) com esbuild:

```
esbuild node_modules/three/build/three.module.js --bundle --minify --format=iife --global-name=THREE --outfile=three.min.js
```

Para atualizar, gere de novo com a versão nova e troque a versão nesta tabela.

## champ-fx (animações por campeão)

Pacote com uma animação para cada um dos 173 campeões (`champ-fx-engine.js`, `champ-fx-base.css` e `champions/<slug>.css|.js`). O `index.html` carrega só o motor e a lista de slugs (`slugs.js`); o `.css` e o `.js` de cada campeão são carregados por `js/fxcampeao.js` na hora em que o campeão aparece (perfil na tela Campeões e hover nos cards da grade). Campeão fora do pacote continua com o efeito desenhado em `js/fxcampeao.js`.
