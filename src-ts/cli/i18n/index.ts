/**
 * i18n - Internationalization support
 */

import { zh } from './zh';
import { en } from './en';

export type Locale = 'zh' | 'en';

export const locales: Record<Locale, typeof zh> = {
  zh,
  en,
};

export function getLocale(lang: string): Locale {
  if (lang === 'en') return 'en';
  return 'zh';
}

export { zh, en };
