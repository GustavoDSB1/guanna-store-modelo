# App Android nativo (Gradle) na Guanna Store

1. No `app/build.gradle.kts`, faça o `versionCode` aceitar `-PversionCodeCi`:
   `versionCode = (project.findProperty("versionCodeCi") as String?)?.toInt() ?: <valor atual>`
2. No job de build do workflow, compile com `-PversionCodeCi=${{ github.run_number }}`.
3. Depois do build, copie o APK assinado para `saida/<slug>-<versionName>-b${{ github.run_number }}-android.apk`.
4. Salve a pasta com `actions/cache/save@v6`: `path: saida`, `key: loja-android-${{ github.run_id }}-${{ github.run_attempt }}`.
5. No job de build, exponha as saídas `versao_base` (o versionName, sem `+` nem espaços) e `assinado` (`true` só se a chave de assinatura real foi usada).
6. Adicione o job:

```yaml
publicar:
  needs: build
  if: github.ref == 'refs/heads/main' && needs.build.outputs.assinado == 'true'
  permissions:
    contents: write
    actions: write
  uses: GustavoDSB1/guanna-store-modelo/.github/workflows/publicar.yml@main
  with:
    nome: <nome na loja>
    versao_base: ${{ needs.build.outputs.versao_base }}
    package_id: <applicationId>
  secrets: inherit
```

7. No repositório, adicione o tópico `guanna-store`.

A loja compara o `versionCode` instalado com o `N` de `versao` (`<versionName>+<N>`); por isso os dois são o `run_number` no CI.
