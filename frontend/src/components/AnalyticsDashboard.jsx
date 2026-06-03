import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Activity,
  AlertCircle,
  BarChart3,
  CheckCircle2,
  Clock3,
  MessageSquare,
  RefreshCw,
  Search,
  Users,
} from 'lucide-react';
import { fetchWithAuth, getApiErrorMessage } from '../lib/api';
import './AnalyticsDashboard.css';

const PERIOD_DAYS = 14;

function formatInteger(value) {
  return Number(value || 0).toLocaleString('pt-BR');
}

function formatPercent(value) {
  if (value === null || value === undefined) {
    return '--';
  }

  return `${Number(value).toLocaleString('pt-BR', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}%`;
}

function formatSeconds(value) {
  if (value === null || value === undefined) {
    return '--';
  }

  return `${Number(value).toLocaleString('pt-BR', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })} s`;
}

function formatDateTime(value) {
  if (!value) {
    return '--';
  }

  return new Date(value).toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });
}

function getPercent(value, maxValue) {
  if (!maxValue) {
    return 0;
  }

  return Math.max(4, Math.round((value / maxValue) * 100));
}

function MetricCard({ icon: Icon, label, value, detail }) {
  return (
    <article className="analytics-metric-card">
      <div className="metric-icon">
        <Icon size={18} />
      </div>
      <div>
        <p className="metric-label">{label}</p>
        <strong>{value}</strong>
        <span>{detail}</span>
      </div>
    </article>
  );
}

function ResponseBar({ label, detail, value, p95 }) {
  const displayValue = value === null || value === undefined ? null : value;
  const width = displayValue === null ? 0 : Math.min(100, Math.max(8, displayValue * 10));

  return (
    <div className="response-row">
      <div>
        <strong>{label}</strong>
        <span>{detail}</span>
      </div>
      <div className="response-bar-area">
        <div className="response-track">
          <div className="response-fill" style={{ width: `${width}%` }} />
        </div>
        <div className="response-values">
          <strong>{formatSeconds(displayValue)}</strong>
          <span>p95 {formatSeconds(p95)}</span>
        </div>
      </div>
    </div>
  );
}

function VolumeDrilldown({ item }) {
  const users = item.users || [];
  const queries = item.queries || [];
  const extraUsers = Math.max((item.users_total || 0) - users.length, 0);
  const extraQueries = Math.max((item.queries_total || 0) - queries.length, 0);

  return (
    <div className="volume-tooltip" role="tooltip">
      <div className="volume-tooltip-header">
        <strong>{item.label}</strong>
        <span>{formatInteger(item.count)} consulta(s)</span>
      </div>

      {users.length > 0 ? (
        <div className="volume-tooltip-section">
          <span className="volume-tooltip-title">Usuarios</span>
          <ul>
            {users.slice(0, 5).map((userItem) => (
              <li key={`${item.date}-${userItem.uid || userItem.label}`}>
                <span>{userItem.label}</span>
                <strong>{formatInteger(userItem.count)}</strong>
              </li>
            ))}
          </ul>
          {extraUsers > 0 && (
            <small>+ {formatInteger(extraUsers)} usuario(s)</small>
          )}
        </div>
      ) : (
        <div className="volume-tooltip-empty">Sem usuarios neste dia.</div>
      )}

      {queries.length > 0 && (
        <div className="volume-tooltip-section volume-tooltip-queries">
          <span className="volume-tooltip-title">Consultas</span>
          <ul>
            {queries.slice(0, 4).map((queryItem, index) => (
              <li key={`${item.date}-${queryItem.time}-${index}`}>
                <time>{queryItem.time}</time>
                <div>
                  <strong>{queryItem.user_label}</strong>
                  <span>{queryItem.question}</span>
                </div>
              </li>
            ))}
          </ul>
          {extraQueries > 0 && (
            <small>+ {formatInteger(extraQueries)} consulta(s)</small>
          )}
        </div>
      )}
    </div>
  );
}

function AnalyticsDashboard({ user }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadAnalytics = useCallback(async () => {
    if (!user) {
      return;
    }

    setLoading(true);
    setError('');

    try {
      const response = await fetchWithAuth(`/api/analytics?period_days=${PERIOD_DAYS}`, {}, user);
      if (!response.ok) {
        throw new Error(await getApiErrorMessage(response));
      }

      setData(await response.json());
    } catch (err) {
      console.error('Erro ao carregar analytics:', err);
      setError(err.message || 'Nao foi possivel carregar o analytics.');
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  const dailyMax = useMemo(
    () => Math.max(...(data?.daily_volume || []).map((item) => item.count), 0),
    [data]
  );
  const hourlyMax = useMemo(
    () => Math.max(...(data?.hourly_usage || []).map((item) => item.count), 0),
    [data]
  );
  const recurringMax = useMemo(
    () => Math.max(...(data?.recurring_questions || []).map((item) => item.count), 0),
    [data]
  );

  if (loading) {
    return (
      <main className="analytics-shell">
        <div className="analytics-loading">
          <div className="analytics-spinner" />
          <span>Carregando analytics...</span>
        </div>
      </main>
    );
  }

  if (error) {
    return (
      <main className="analytics-shell">
        <section className="analytics-error">
          <AlertCircle size={22} />
          <div>
            <strong>Analytics indisponivel</strong>
            <span>{error}</span>
          </div>
          <button onClick={loadAnalytics}>
            <RefreshCw size={16} />
            Tentar novamente
          </button>
        </section>
      </main>
    );
  }

  const totals = data?.totals || {};
  const responseTimes = data?.response_times || {};
  const dataQuality = data?.data_quality || {};

  return (
    <main className="analytics-shell">
      <section className="analytics-hero">
        <div>
          <h1>Analytics</h1>
          <p>Visao auditavel global dos usuarios autenticados do CORA.</p>
        </div>
        <div className="analytics-actions">
          <span>Atualizado em {formatDateTime(data?.updated_at)}</span>
          <button onClick={loadAnalytics} title="Atualizar analytics" aria-label="Atualizar analytics">
            <RefreshCw size={16} />
          </button>
        </div>
      </section>

      <section className="analytics-metrics-grid">
        <MetricCard
          icon={MessageSquare}
          label="Consultas realizadas"
          value={formatInteger(totals.queries)}
          detail={`${formatInteger(totals.conversations)} conversas registradas`}
        />
        <MetricCard
          icon={Users}
          label="Usuarios atendidos"
          value={formatInteger(totals.users)}
          detail={`${formatInteger(totals.messages)} mensagens no periodo`}
        />
        <MetricCard
          icon={Clock3}
          label="Tempo medio"
          value={formatSeconds(responseTimes.total_avg)}
          detail={`p95 ${formatSeconds(responseTimes.total_p95)}`}
        />
        <MetricCard
          icon={CheckCircle2}
          label="Taxa de sucesso"
          value={formatPercent(totals.success_rate)}
          detail={`${formatInteger(totals.successful_responses)} consultas concluidas`}
        />
      </section>

      <section className="analytics-panel">
        <div className="analytics-panel-title">
          <Activity size={18} />
          <div>
            <h2>Tempo de resposta</h2>
            <p>Drill-down entre consulta completa, busca documental e geracao da resposta.</p>
          </div>
        </div>

        <div className="response-summary-grid">
          <article>
            <span>Tempo medio por consulta</span>
            <strong>{formatSeconds(responseTimes.total_avg)}</strong>
            <small>p95 {formatSeconds(responseTimes.total_p95)}</small>
          </article>
          <article>
            <span>Pico de uso</span>
            <strong>{responseTimes.peak_hour || '00:00'}</strong>
            <small>{formatInteger(responseTimes.peak_count)} consultas</small>
          </article>
          <article>
            <span>Busca no Pinecone</span>
            <strong>{formatSeconds(responseTimes.pinecone_avg)}</strong>
            <small>p95 {formatSeconds(responseTimes.pinecone_p95)}</small>
          </article>
          <article>
            <span>Geracao do LLM</span>
            <strong>{formatSeconds(responseTimes.llm_avg)}</strong>
            <small>p95 {formatSeconds(responseTimes.llm_p95)}</small>
          </article>
        </div>

        <div className="response-bars">
          <ResponseBar
            label="Consulta completa"
            detail="Tempo total medio percebido pelo usuario."
            value={responseTimes.total_avg}
            p95={responseTimes.total_p95}
          />
          <ResponseBar
            label="Busca documental"
            detail="Tempo medio de recuperacao dos documentos no Pinecone."
            value={responseTimes.pinecone_avg}
            p95={responseTimes.pinecone_p95}
          />
          <ResponseBar
            label="Geracao pelo modelo"
            detail="Tempo medio gasto na redacao da resposta pelo Gemini."
            value={responseTimes.llm_avg}
            p95={responseTimes.llm_p95}
          />
        </div>

        {(dataQuality.responses_with_pinecone_timing || 0) === 0 && (
          <div className="analytics-data-note">
            Os tempos separados de Pinecone e LLM aparecem nas novas consultas geradas apos esta versao.
          </div>
        )}
      </section>

      <section className="analytics-panel">
        <div className="analytics-panel-title">
          <MessageSquare size={18} />
          <div>
            <h2>Volume de consultas</h2>
            <p>Evolucao diaria dos ultimos {PERIOD_DAYS} dias.</p>
          </div>
        </div>

        <div className="volume-chart">
          {(data?.daily_volume || []).map((item, index) => {
            const edgeClass = index < 2 ? 'edge-left' : index > (data.daily_volume.length - 3) ? 'edge-right' : '';
            return (
            <div
              className={`volume-day ${edgeClass}`}
              key={item.date}
              tabIndex={0}
              aria-label={`${item.label}: ${formatInteger(item.count)} consulta(s)`}
            >
              <div className="volume-track">
                <div
                  className="volume-bar"
                  style={{ height: `${getPercent(item.count, dailyMax)}%` }}
                />
              </div>
              <VolumeDrilldown item={item} />
              <strong>{formatInteger(item.count)}</strong>
              <span>{item.label}</span>
            </div>
            );
          })}
        </div>
      </section>

      <section className="analytics-panel">
        <div className="analytics-panel-title">
          <Clock3 size={18} />
          <div>
            <h2>Horarios de maior uso</h2>
            <p>Distribuicao das consultas ao longo do dia.</p>
          </div>
        </div>

        <div className="hour-grid">
          {(data?.hourly_usage || []).map((item) => {
            const intensity = getPercent(item.count, hourlyMax) / 100;
            return (
              <article
                className="hour-cell"
                key={item.hour}
                style={{
                  '--hour-alpha-primary': Math.min(0.28, intensity * 0.28),
                  '--hour-alpha-secondary': Math.min(0.22, intensity * 0.22),
                }}
              >
                <span>{item.label}</span>
                <strong>{formatInteger(item.count)}</strong>
              </article>
            );
          })}
        </div>
      </section>

      <section className="analytics-panel">
        <div className="analytics-panel-title">
          <Search size={18} />
          <div>
            <h2>Perguntas mais recorrentes</h2>
            <p>Consultas repetidas que ajudam a entender a demanda dominante.</p>
          </div>
        </div>

        <div className="recurring-list">
          {(data?.recurring_questions || []).length > 0 ? (
            data.recurring_questions.map((item) => (
              <article className="recurring-item" key={item.question}>
                <div>
                  <strong>{item.question}</strong>
                  <span>{formatInteger(item.count)} ocorrencia(s)</span>
                </div>
                <div className="recurring-track">
                  <div
                    className="recurring-fill"
                    style={{ width: `${getPercent(item.count, recurringMax)}%` }}
                  />
                </div>
              </article>
            ))
          ) : (
            <div className="analytics-empty-state">
              <BarChart3 size={22} />
              <span>Ainda nao ha repeticoes suficientes no periodo.</span>
            </div>
          )}
        </div>
      </section>
    </main>
  );
}

export default AnalyticsDashboard;
