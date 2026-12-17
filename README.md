# guanna-store-modelo

Workflows reutilizáveis que publicam apps na Guanna Store.

## Como usar em um app Flutter

1. Copie `modelos/flutter/loja.yml` para `.github/workflows/loja.yml` do app.
2. Troque `__OWNER__` pelo seu usuario do GitHub (na linha `uses:` do job `publicar`).
3. No repositorio do app, configure os secrets `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` e `ANDROID_KEY_PASSWORD` (mesma keystore em todos os apps) e a variavel `STORE_CLIENT_ID` (o dart-define continua `GITHUB_CLIENT_ID`). Se este repositorio for privado, crie tambem o secret `MODELO_TOKEN` (token com leitura de conteudo).
4. Adicione o topico `guanna-store` ao repositorio do app.
5. Ajuste `nome`, `package_id`, `executavel` e `icone` no job `publicar`. O `android/app/build.gradle.kts` deve ler `key.properties` (veja o do app guanna-store).

Push na `main` gera uma pre-release `dev-<N>` (canal teste, mantem so as 10 mais novas). Tag `vX.Y.Z` gera um Release estavel.

Observacoes:

- As senhas da keystore (ANDROID_KEYSTORE_PASSWORD, ANDROID_KEY_PASSWORD) nao podem conter \.
- Os arquivos do Release se chamam <app>-<X.Y.Z>-b<N>-android.apk e <app>-<X.Y.Z>-b<N>-windows.zip (o GitHub troca + em nomes de arquivo); a versao dentro do loja.json continua X.Y.Z+N.
- Para Release estavel, a tag precisa ser igual a  + versao do pubspec.yaml (ex.: 0.1.0 com ersion: 0.1.0+1).
