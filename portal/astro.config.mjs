import { existsSync, readFileSync } from 'node:fs';
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import { satteri } from '@astrojs/markdown-satteri';
import { guideSidebarItems, normalizeBase } from './scripts/prepare.mjs';

const site = new URL(process.env.DOCS_SITE ?? 'https://hymathew.github.io');
if (site.protocol !== 'https:' || site.username || site.password || site.search || site.hash || site.pathname !== '/') {
  throw new Error('DOCS_SITE must be an HTTPS origin without credentials or path');
}
const manifestUrl = new URL('./.generated/public/source-manifest.json', import.meta.url);
const routes = existsSync(manifestUrl)
  ? JSON.parse(readFileSync(manifestUrl, 'utf8')).pages.map(page => page.route)
  : [];
const entryGuides = ['guides/evaluation-rt0705', 'guides/livraison', 'guides/architecture-flagship', 'guides/flagship', 'guides/deploiement', 'guides/demonstration-remotelabz', 'guides/firewall-remotelabz', 'guides/api', 'guides/magnum-opus', 'guides/product', 'guides/design'];
const base = normalizeBase(process.env.DOCS_BASE ?? '/cinevault-infra-report');
const shareImage = new URL(base + '/sources/docs/flagship/social-preview.png', site).href;

export default defineConfig({
  site: site.origin,
  base: base || '/',
  output: 'static',
  markdown: { processor: satteri({ features: { directive: true } }) },
  srcDir: './.generated/src',
  publicDir: './.generated/public',
  integrations: [starlight({
    title: 'CineVault · Documentation',
    description: 'CineVault Auteur, vidéothèque collaborative et projet RT0705. Architecture distribuée, sécurité, procédures de reproduction et preuves de qualification.',
    components: { Hero: './src/components/FlagshipHero.astro' },
    head: [
      { tag: 'meta', attrs: { property: 'og:image', content: shareImage } },
      { tag: 'meta', attrs: { property: 'og:image:alt', content: 'CineVault Infrastructure et les trois machines RemoteLabz' } },
      { tag: 'meta', attrs: { name: 'twitter:card', content: 'summary_large_image' } },
    ],
    locales: { root: { label: 'Français', lang: 'fr' } },
    customCss: ['./styles/tokens.css'],
    social: [{ icon: 'github', label: 'Sources du projet', href: 'https://github.com/HyMathew/cinevault-infra-report' }],
    sidebar: [
      { label: 'Commencer', items: [
        { label: 'Accueil', slug: '' },
        { label: 'Évaluation RT0705', slug: 'guides/evaluation-rt0705' },
        { label: 'Versions et preuves', slug: 'guides/livraison' },
        { label: 'Démarrage local', slug: 'guides/deploiement' },
      ] },
      { label: 'Comprendre', items: [
        { label: 'Atlas technique', slug: 'guides/architecture-flagship' },
        { label: 'Galerie Auteur', slug: 'guides/flagship' },
        { label: 'Parcours et règles produit', slug: 'guides/product' },
        { label: 'Contrat HTTP', slug: 'guides/api' },
      ] },
      { label: 'Exploiter', items: [
        { label: 'Démonstration RemoteLabz', slug: 'guides/demonstration-remotelabz' },
        { label: 'Pare-feu hôte', slug: 'guides/firewall-remotelabz' },
      ] },
      { label: 'Conception et travaux distincts', items: [
        { label: 'Guide Magnum Opus', slug: 'guides/magnum-opus' },
        { label: 'Conception historique', slug: 'guides/design' },
      ] },
      { label: 'Guides et qualification', items: guideSidebarItems(routes, entryGuides) },
      { label: 'Preuves historiques', items: [{ autogenerate: { directory: 'records/evidence', collapsed: true } }] },
      { label: 'Rapport versionné', items: [{ autogenerate: { directory: 'records/report', collapsed: true } }] },
    ],
    tableOfContents: { minHeadingLevel: 2, maxHeadingLevel: 3 },
    lastUpdated: false,
  })],
});
