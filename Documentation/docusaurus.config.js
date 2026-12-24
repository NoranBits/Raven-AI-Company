const config = {
  title: 'Raven AI Company',
  tagline: 'Helyi, forráshoz kötött AI-architektúra',
  url: 'http://localhost:3000',
  baseUrl: '/',
  trailingSlash: true,
  noIndex: true,
  onBrokenLinks: 'throw',
  markdown: {format: 'md', hooks: {onBrokenMarkdownLinks: 'throw'}},
  i18n: {defaultLocale: 'hu', locales: ['hu'], localeConfigs: {hu: {label: 'Magyar'}, en: {label: 'English'}}},
  presets: [['classic', {docs: {path: 'generated/docs', routeBasePath: 'docs', sidebarPath: './sidebars.js'}, blog: false, theme: {customCss: './src/css/custom.css'}}]],
  themeConfig: {
    colorMode: {defaultMode: 'dark', disableSwitch: true, respectPrefersColorScheme: false},
    navbar: {title: 'RAVEN / AI COMPANY', items: [{to: '/', label: 'Rendszertérkép', position: 'left'}, {to: '/docs/sources',label: 'Forráskönyvtár',position: 'left'}]},
    footer: {style: 'dark', copyright: 'Raven AI Company · helyi vizuális nézet · a forrásfájlok az irányadók'}
  }
};
export default config;
