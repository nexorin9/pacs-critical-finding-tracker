import express, { Application, Request, Response, NextFunction } from 'express';
import cors from 'cors';
import path from 'path';
import http from 'http';
import { apiRouter } from './routes/api';

const app: Application = express();
const PORT = process.env.PORT || 3000;
const SHUTDOWN_TIMEOUT = 10000; // 10 seconds

let server: http.Server | null = null;
let isShuttingDown = false;

// Middleware
app.use(cors());
app.use(express.json());

// Serve static files from public directory
app.use(express.static(path.join(__dirname, '../../public')));

// API routes
app.use('/api', apiRouter);

// Health check endpoint
app.get('/health', (_req: Request, res: Response) => {
  if (isShuttingDown) {
    res.status(503).json({ status: 'shutting_down', version: '1.0.0' });
    return;
  }
  res.json({
    status: 'ok',
    version: '1.0.0',
    timestamp: new Date().toISOString()
  });
});

// Error handling middleware
app.use((err: Error, _req: Request, res: Response, _next: NextFunction) => {
  console.error('Server error:', err.message);
  if (isShuttingDown) {
    res.status(503).json({ error: 'Service unavailable' });
    return;
  }
  res.status(500).json({
    error: 'Internal server error',
    message: err.message
  });
});

// Graceful shutdown
function gracefulShutdown(signal: string): void {
  if (isShuttingDown) {
    console.log(`\n${signal}: shutdown already in progress, ignoring repeated signal`);
    return;
  }
  isShuttingDown = true;
  console.log(`\n${signal} received, starting graceful shutdown...`);
  console.log(`No new requests will be accepted (health check returns 503)`);

  if (!server) {
    console.log('No server to close, exiting immediately');
    process.exit(0);
    return;
  }

  // Stop accepting new connections
  server.close((err) => {
    if (err) {
      console.error('Error closing server:', err.message);
      process.exit(1);
    }
    console.log('HTTP server closed');
    process.exit(0);
  });

  // Force exit after timeout
  setTimeout(() => {
    console.error(`Forced shutdown after ${SHUTDOWN_TIMEOUT}ms timeout`);
    process.exit(1);
  }, SHUTDOWN_TIMEOUT);
}

process.on('SIGTERM', () => gracefulShutdown('SIGTERM'));
process.on('SIGINT', () => gracefulShutdown('SIGINT'));

// Handle uncaught exceptions
process.on('uncaughtException', (err: Error) => {
  console.error('Uncaught exception:', err.message);
  gracefulShutdown('uncaughtException');
});

process.on('unhandledRejection', (reason: unknown) => {
  console.error('Unhandled rejection:', reason);
  gracefulShutdown('unhandledRejection');
});

// Start server
if (require.main === module) {
  server = app.listen(PORT, () => {
    console.log(`Server running on http://localhost:${PORT}`);
    console.log(`Health check: http://localhost:${PORT}/health`);
    console.log(`API endpoints:`);
    console.log(`  - GET /api/escalations`);
    console.log(`  - GET /api/stats`);
    console.log(`  - GET /api/by-dept`);
  });
}

export { app, server };