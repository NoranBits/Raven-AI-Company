const config = {
  title: 'Raven AI Company',
  tagline: 'Local, source-linked AI architecture',
  url: 'http://localhost:3000',
  baseUrl: '/',
  trailingSlash: true,
  noIndex: true,
  onBrokenLinks: 'throw',
  markdown: {format: 'md', hooks: {onBrokenMarkdownLinks: 'throw'}},
  i18n: {defaultLocale: 'en', locales: ['en']},
  presets: [['classic', {docs: {path: 'generated/docs', routeBasePath: 'docs', sidebarPath: './sidebars.js'}, blog: false, theme: {customCss: './src/css/custom.css'}}]],
  themeConfig: {
    colorMode: {defaultMode: 'dark', disableSwitch: true, respectPrefersColorScheme: false},
    navbar: {title: 'RAVEN / AI COMPANY', items: [{to: '/', label: 'Architecture map', position: 'left'}, {to: '/docs/sources',label: 'Source library',position: 'left'}, {to: '/hu/', label: 'Magyar',position: 'right'}]},
    footer: {style: 'dark', copyright: 'Raven AI Company · local visual view · source files are authoritative'}
  }
};
export default config;
