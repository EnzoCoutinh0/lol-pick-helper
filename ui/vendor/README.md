# Bibliotecas de terceiros (ui/vendor)

Arquivos prontos, sem npm: a pasta `ui` já vai inteira para o instalador (`--add-data "ui;ui"` no build.bat), então funcionam offline.

| Arquivo | Biblioteca | Versão | Global | Licença |
|---|---|---|---|---|
| `motion.min.js` | [Motion](https://motion.dev) (versão JS, sem React) | 15.0.2 | `Motion` | MIT (`LICENSE-motion.md`) |
| `three.min.js` | [Three.js](https://threejs.org) | r187 (0.187.0) | `THREE` | MIT (`LICENSE-three.txt`) |

Nenhuma página carrega estes arquivos ainda. Para usar, inclua antes do script que precisa deles:

```html
<script src="vendor/motion.min.js"></script>
<script src="vendor/three.min.js"></script>
```

```js
// Motion
Motion.animate(".card", { opacity: [0, 1], y: [12, 0] }, { duration: 0.3 });
Motion.inView(".secao", (el) => Motion.animate(el, { opacity: 1 }));

// Three.js
const renderer = new THREE.WebGLRenderer({ canvas: document.querySelector("#c"), alpha: true });
```

`motion.min.js` é o `dist/motion.js` do pacote npm `motion`. `three.min.js` é o `build/three.module.js` do pacote npm `three`, empacotado como script comum (global `THREE`) com esbuild:

```
esbuild node_modules/three/build/three.module.js --bundle --minify --format=iife --global-name=THREE --outfile=three.min.js
```

Para atualizar, gere de novo com a versão nova e troque a versão nesta tabela.
