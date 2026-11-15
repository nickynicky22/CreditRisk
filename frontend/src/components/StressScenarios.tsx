import type { StressScenario } from '../types'
import { formatFcfa, formatPercent } from '../lib/formatters'

const SCENARIO_LABELS: Record<string, string> = {
  normal: 'Situation actuelle',
  baisse_revenu_10: 'Baisse de revenu de 10 %',
  baisse_revenu_20: 'Baisse de revenu de 20 %',
  hausse_charges_10: 'Hausse des charges de 10 %',
}

interface StressScenariosProps {
  scenarios: StressScenario[]
}

/**
 * Résistance aux chocs du LOT 2B.
 *
 * Affichage informatif : ces scénarios ne modifient ni le statut ni la
 * décision. Le contrôle d'accès et la décision restent côté serveur.
 */
export function StressScenarios({ scenarios }: StressScenariosProps) {
  if (!scenarios.length) return null

  return (
    <div className="editorial-rule pt-8 mb-10">
      <h2 className="font-display text-lg mb-2">Résistance aux chocs</h2>
      <p className="text-xs text-[var(--color-mineral)] mb-4">
        Information seulement : ces scénarios ne modifient pas la décision.
      </p>
      <table className="w-full text-sm">
        <caption className="sr-only">
          Reste à vivre et taux d'endettement simulés sous quatre chocs
        </caption>
        <thead>
          <tr className="text-left text-xs uppercase tracking-wide text-[var(--color-mineral)]">
            <th scope="col" className="pb-3 font-normal">Scénario</th>
            <th scope="col" className="pb-3 font-normal">Reste à vivre</th>
            <th scope="col" className="pb-3 font-normal">DTI</th>
            <th scope="col" className="pb-3 font-normal">Repère</th>
          </tr>
        </thead>
        <tbody>
          {scenarios.map((scenario) => (
            <tr key={scenario.scenario_type} className="border-t border-[var(--color-line)]">
              <th scope="row" className="py-3 text-left font-normal">
                {SCENARIO_LABELS[scenario.scenario_type] ?? scenario.scenario_type}
              </th>
              <td className="py-3 font-mono-num">
                {formatFcfa(scenario.stressed_disposable_income_fcfa)}
              </td>
              <td className="py-3 font-mono-num">{formatPercent(scenario.stressed_dti_ratio)}</td>
              <td
                className="py-3"
                style={{
                  color: scenario.passes_scenario
                    ? 'var(--color-trust-green)'
                    : 'var(--color-risk-tres-eleve)',
                }}
              >
                {scenario.passes_scenario ? 'Seuils respectés' : 'Seuils dépassés'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
