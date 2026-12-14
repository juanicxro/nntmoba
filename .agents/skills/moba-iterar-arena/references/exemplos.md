# Exemplo: ruínas da selva

Origem: PR 18 (merge `3bc06fb`, revisão `4d6f77f`), já integrada à `main`. Passe visual que preservou a navegação.

Critério a aprender, não valores: mudar a aparência não concede licença para mudar a navegação. A prova mecânica está em `ArenaSceneTests.SceneryPreservesEverySolidAndCastsShadows` (PlayMode): confere que cada sólido do layout mantém um colisor, na camada, nas dimensões e na posição esperadas, e que o cenário projeta sombras. Os testes de layout e de enquadramento completam a prova.

Checklist rápido:

- [ ] Câmera jogável e panorama antes e depois.
- [ ] Mesmas proporções de tela da `README.md`.
- [ ] Clique no piso e destino mantido quando o raio acerta colisor.
- [ ] Teste de cenário que verifica colisores, testes de layout e de enquadramento executados e relatados.
