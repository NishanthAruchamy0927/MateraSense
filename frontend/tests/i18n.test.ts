import { describe, expect, it } from 'vitest';
import { t } from '../src/utils/i18n';

describe('Stage51A multilingual readiness', () => {
  it('provides English, Hindi and Gujarati shell labels', () => {
    expect(t('dashboard', 'en')).toBe('Labour Dashboard');
    expect(t('dashboard', 'hi')).toBe('श्रम डैशबोर्ड');
    expect(t('dashboard', 'gu')).toBe('પ્રસૂતિ ડેશબોર્ડ');
  });

  it('keeps clinical translation caveat explicit', () => {
    expect(t('noClinicalTranslation', 'en')).toContain('not machine-translated');
    expect(t('noClinicalTranslation', 'hi')).toContain('क्लिनिकल');
    expect(t('noClinicalTranslation', 'gu')).toContain('મશીન-અનુવાદિત');
  });

  it('provides dashboard prioritization labels in all languages', () => {
    expect(t('allPatients', 'en')).toBe('All patients');
    expect(t('allPatients', 'hi')).toContain('रोगी');
    expect(t('allPatients', 'gu')).toContain('દર્દી');
    expect(t('missingObservation', 'hi')).toContain('प्रेक्षण');
    expect(t('missingObservation', 'gu')).toContain('નિરીક્ષણ');
  });

  it('provides downtime and alert metrics labels in all languages', () => {
    expect(t('paperFallback', 'en')).toContain('Paper fallback');
    expect(t('paperFallback', 'hi')).toContain('फॉल्बैक');
    expect(t('paperFallback', 'gu')).toContain('ફૉલબેક');
  });
});
