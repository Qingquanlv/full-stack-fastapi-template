import type { Plugin } from 'vite';

const BRIDGE_PATH = '/__oc_bridge.js';
const LOOPBACK_BRIDGE_URL = `http://127.0.0.1:${process.env.OPENCHAMBER_PORT || '3001'}/__app_preview_bridge.js`;

export function ocBridgePlugin(): Plugin {
  const studioOrigin = (process.env.OPENCHAMBER_STUDIO_ORIGIN || '').trim();
  const frameAncestors = studioOrigin
    ? `frame-ancestors 'self' ${studioOrigin}`
    : "frame-ancestors 'self'";

  return {
    name: 'vite-plugin-oc-bridge',
    config() {
      return {
        server: {
          host: '0.0.0.0',
          port: Number(process.env.OPENCHAMBER_PREVIEW_TARGET_PORT || '5173'),
          allowedHosts: true,
        },
      };
    },
    configureServer(server) {
      server.middlewares.use(async (req, res, next) => {
        res.setHeader('Content-Security-Policy', frameAncestors);

        const requestUrl = req.url?.split('?')[0];
        if (requestUrl !== BRIDGE_PATH) {
          next();
          return;
        }

        try {
          const upstream = await fetch(LOOPBACK_BRIDGE_URL);
          if (!upstream.ok) {
            res.statusCode = upstream.status;
            res.setHeader('Content-Type', 'text/plain; charset=utf-8');
            res.end(`Failed to fetch OpenChamber preview bridge (${upstream.status})`);
            return;
          }
          const body = await upstream.text();
          res.statusCode = 200;
          res.setHeader('Content-Type', 'application/javascript; charset=utf-8');
          res.setHeader('Cache-Control', 'no-store');
          res.end(body);
        } catch {
          res.statusCode = 502;
          res.setHeader('Content-Type', 'text/plain; charset=utf-8');
          res.end('OpenChamber preview bridge is unavailable');
        }
      });
    },
    transformIndexHtml(html) {
      const escapedOrigin = studioOrigin.replace(/"/g, '&quot;');
      const scriptTag = `<script src="${BRIDGE_PATH}" data-studio-origin="${escapedOrigin}"></script>`;
      if (html.includes('</head>')) {
        return html.replace('</head>', `  ${scriptTag}\n  </head>`);
      }
      return `${scriptTag}\n${html}`;
    },
  };
}

export default ocBridgePlugin;
