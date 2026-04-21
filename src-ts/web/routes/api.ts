import { Router, Request, Response } from 'express';
import { EscalationController } from '../controllers/escalationController';

const router = Router();
const controller = new EscalationController();

// GET /api/escalations - List all escalations
router.get('/escalations', (req: Request, res: Response) => {
  try {
    const result = controller.getEscalations(req.query);
    res.json(result);
  } catch (error) {
    console.error('Error fetching escalations:', error);
    res.status(500).json({ error: 'Failed to fetch escalations' });
  }
});

// GET /api/stats - Get summary statistics
router.get('/stats', (_req: Request, res: Response) => {
  try {
    const stats = controller.getStats();
    res.json(stats);
  } catch (error) {
    console.error('Error fetching stats:', error);
    res.status(500).json({ error: 'Failed to fetch stats' });
  }
});

// GET /api/by-dept - Get department distribution
router.get('/by-dept', (_req: Request, res: Response) => {
  try {
    const byDept = controller.getByDepartment();
    res.json(byDept);
  } catch (error) {
    console.error('Error fetching by-dept:', error);
    res.status(500).json({ error: 'Failed to fetch department distribution' });
  }
});

export { router as apiRouter };