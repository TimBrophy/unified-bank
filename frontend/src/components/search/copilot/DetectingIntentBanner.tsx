import { EuiLoadingSpinner, EuiText } from '@elastic/eui';

export function DetectingIntentBanner() {
  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: 8,
        padding: '8px 12px',
        marginBottom: 12,
        borderRadius: 6,
        background: 'var(--euiColorLightestShade)',
        border: '1px solid var(--euiColorLightShade)',
      }}
    >
      <EuiLoadingSpinner size="m" />
      <EuiText size="s">
        <p style={{ margin: 0 }}>Checking whether this query needs agent help…</p>
      </EuiText>
    </div>
  );
}

export default DetectingIntentBanner;
