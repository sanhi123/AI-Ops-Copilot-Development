import React, { useEffect, useState } from 'react';
import api from '../api';
import KPIChart from './KPIChart';

interface KPI {
  product: string;
  revenue: number;
}

const Dashboard: React.FC = () => {
  const [kpis, setKpis] = useState<KPI[]>([]);
  const [batchId, setBatchId] = useState<string>('');

  useEffect(() => {
    if (batchId) {
      api
        .get<KPI[]>(`/kpi/sales_by_product?batch_id=${batchId}`)
        .then((res) => setKpis(res.data))
        .catch(console.error);
    }
  }, [batchId]);

  return (
    <div className="dashboard">
      <h1 className="title">AI Ops Copilot Dashboard</h1>
      <input
        type="text"
        placeholder="Batch UUID"
        value={batchId}
        onChange={(e) => setBatchId(e.target.value)}
        className="input-field"
      />
      {kpis.length > 0 && <KPIChart data={kpis} />}
    </div>
  );
};

export default Dashboard;
