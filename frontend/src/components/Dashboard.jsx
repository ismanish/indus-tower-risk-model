import { useState } from "react";
import MetricsBar from "./MetricsBar";
import RiskMap from "./RiskMap";
import RiskDistribution from "./RiskDistribution";
import AlertsPanel from "./AlertsPanel";
import SiteDetail from "./SiteDetail";

export default function Dashboard() {
  const [selectedSiteId, setSelectedSiteId] = useState(null);

  return (
    <div className="min-h-screen bg-navy-900 flex flex-col">
      <MetricsBar />

      <main className="flex-1 flex gap-4 p-4 overflow-hidden">
        {/* Left column — 60% */}
        <div className="flex-[3] space-y-4 overflow-y-auto pr-1">
          <RiskMap onSiteSelect={setSelectedSiteId} />
          <RiskDistribution />
        </div>

        {/* Right column — 40% */}
        <div className="flex-[2] overflow-hidden">
          <AlertsPanel onSiteSelect={setSelectedSiteId} />
        </div>
      </main>

      {/* Site detail slide-over */}
      {selectedSiteId && (
        <>
          <div
            className="fixed inset-0 bg-black/40 z-30"
            onClick={() => setSelectedSiteId(null)}
          />
          <SiteDetail
            siteId={selectedSiteId}
            onClose={() => setSelectedSiteId(null)}
          />
        </>
      )}
    </div>
  );
}
