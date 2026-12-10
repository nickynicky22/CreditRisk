export function MethodPage() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-8 sm:px-6 md:px-10 md:py-12">
      <p className="font-mono-num text-xs uppercase tracking-widest text-[var(--color-mineral)] mb-2">
        Transparence
      </p>
      <h1 className="font-display text-3xl mb-6">Fiche de la méthode</h1>

      <section className="editorial-rule pt-8 mb-8">
        <h2 className="font-display text-lg mb-3">Nature de l'indice</h2>
        <p className="text-sm leading-relaxed">
          L'indice de risque est calculé par un moteur de règles déterministe à partir
          des données du dossier et du référentiel de politique de crédit applicable.
          Il sert à classer et à expliquer un dossier. Ce n'est ni un score de crédit
          calibré, ni une probabilité de défaut.
        </p>
        <p className="text-sm leading-relaxed mt-3">
          Chaque décision est une recommandation soumise à un analyste habilité. Le
          moteur ne change jamais le statut d'un dossier : la décision finale est
          humaine, motivée et traçable.
        </p>
      </section>

      <section className="editorial-rule pt-8 mb-8">
        <h2 className="font-display text-lg mb-3">Ce que la méthode n'est pas</h2>
        <ul className="space-y-2 text-sm">
          <li>— Aucune probabilité de défaut n'est calibrée sur des défauts observés.</li>
          <li>— Aucun modèle d'apprentissage automatique n'est utilisé pour décider.</li>
          <li>— L'indice n'est pas comparable d'une institution à l'autre.</li>
          <li>— Une donnée manquante n'est jamais remplacée par une valeur inventée.</li>
        </ul>
      </section>

      <section className="editorial-rule pt-8 mb-8">
        <h2 className="font-display text-lg mb-3">Référentiel et seuils</h2>
        <p className="text-sm leading-relaxed">
          Les seuils sont lus dans la version du référentiel utilisée pour le dossier.
          La version et son empreinte sont enregistrées avec la décision et renvoyées
          avec l'analyse. Modifier un seuil, une règle ou le taux d'usure crée une
          nouvelle version : la décision historique reste rattachée à l'ancienne.
        </p>
        <p className="text-sm leading-relaxed mt-3">
          Les règles de personnes physiques et celles des personnes morales sont
          séparées. Un dossier d'entreprise n'utilise ni l'indice ni les règles de
          décision des particuliers.
        </p>
      </section>

      <section className="editorial-rule pt-8 mb-8">
        <h2 className="font-display text-lg mb-3">Explication assistée</h2>
        <p className="text-sm leading-relaxed">
          L'IA ne produit qu'un texte d'explication. Elle reçoit des faits structurés,
          sans nom, sans coordonnées et sans identifiant de dossier. Sa réponse est
          validée par un schéma strict ; une réponse invalide, un délai dépassé, une
          erreur réseau ou un quota dépassé déclenchent une explication locale.
        </p>
        <p className="text-sm leading-relaxed mt-3">
          Si le texte contredit le résultat des règles, les règles l'emportent. L'écart
          est signalé à l'analyste et journalisé. Le mode par défaut est désactivé ;
          le mode cloud est refusé sur des données déclarées réelles.
        </p>
      </section>

      <section className="editorial-rule pt-8 mb-8">
        <h2 className="font-display text-lg mb-3">Limites connues</h2>
        <ul className="space-y-2 text-sm text-[var(--color-mineral)]">
          <li>— La qualité de l'indice dépend de la qualité et de la complétude des données saisies.</li>
          <li>— Les pondérations du moteur de règles ne sont pas encore validées sur un portefeuille historique.</li>
          <li>— La performance et la calibration du dispositif doivent être suivies avant tout usage élargi.</li>
          <li>— Une explication assistée peut être incomplète : elle ne remplace pas l'examen du dossier.</li>
        </ul>
      </section>
    </div>
  )
}
