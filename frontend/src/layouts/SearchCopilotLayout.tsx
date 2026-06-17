/**
 * SearchCopilotLayout — Slide-in chat beside search results.
 *
 * When split: fixed viewport below app header, results ~58% + chat ~40%.
 * Chat panel animates width/opacity for split search + agent layout.
 */

import type { CSSProperties, ReactNode } from 'react';
import { useEffect, useState } from 'react';

export interface SearchCopilotLayoutProps {
  isSplit: boolean;
  resultsPanel: ReactNode;
  chatPanel: ReactNode;
  headerHeight?: number;
  resultsWidthPercent?: number;
  chatWidthPercent?: number;
  gapPercent?: number;
}

function useIsNarrow() {
  const [isNarrow, setIsNarrow] = useState(false);

  useEffect(() => {
    const update = () => setIsNarrow(window.innerWidth < 1024);
    update();
    window.addEventListener('resize', update);
    return () => window.removeEventListener('resize', update);
  }, []);

  return isNarrow;
}

export function SearchCopilotLayout({
  isSplit,
  resultsPanel,
  chatPanel,
  headerHeight = 56,
  resultsWidthPercent = 58,
  chatWidthPercent = 40,
  gapPercent = 2,
}: SearchCopilotLayoutProps) {
  const isNarrow = useIsNarrow();

  const containerStyle: CSSProperties = isSplit
    ? {
        position: 'fixed',
        top: headerHeight,
        left: 0,
        right: 0,
        bottom: 0,
        display: 'flex',
        flexDirection: isNarrow ? 'column' : 'row',
        overflow: 'hidden',
        padding: isNarrow ? '8px 16px 16px' : '16px 24px',
        gap: isNarrow ? 8 : `${gapPercent}%`,
        boxSizing: 'border-box',
        zIndex: 2,
        background: 'var(--euiBodyBackgroundColor, var(--euiColorEmptyShade))',
      }
    : {
        display: 'block',
      };

  const resultsStyle: CSSProperties = isSplit
    ? {
        flex: isNarrow ? '1 1 55%' : `0 0 ${resultsWidthPercent}%`,
        minWidth: 0,
        minHeight: 0,
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden',
        transition: 'flex-basis 300ms ease, width 300ms ease',
      }
    : {};

  const chatStyle: CSSProperties = isSplit
    ? {
        flex: isNarrow ? '0 0 45%' : `0 0 ${chatWidthPercent}%`,
        minWidth: 0,
        minHeight: 0,
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden',
        opacity: 1,
        transition: 'flex-basis 300ms ease, opacity 300ms ease, width 300ms ease',
      }
    : {
        width: 0,
        height: 0,
        overflow: 'hidden',
        opacity: 0,
        pointerEvents: 'none',
      };

  return (
    <div style={containerStyle}>
      <div style={resultsStyle}>{resultsPanel}</div>
      <div style={chatStyle} aria-hidden={!isSplit}>
        {isSplit ? chatPanel : null}
      </div>
    </div>
  );
}

export default SearchCopilotLayout;
