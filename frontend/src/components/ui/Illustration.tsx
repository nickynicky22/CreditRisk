type IllustrationProps = {
  /** Nom commun du fichier dans /images (sans extension). */
  name: string
  /** Texte alternatif. Ignoré si l'image est décorative. */
  alt: string
  className?: string
  loading?: 'eager' | 'lazy'
  decorative?: boolean
  width?: number
  height?: number
}

/**
 * Image du référentiel visuel : WebP en priorité, PNG en repli.
 * `picture` utilise `display: contents` pour ne pas modifier la mise en page.
 */
export function Illustration({
  name,
  alt,
  className,
  loading = 'lazy',
  decorative = false,
  width,
  height,
}: IllustrationProps) {
  const base = `/images/${name}`
  return (
    <picture className="contents">
      <source srcSet={`${base}.webp`} type="image/webp" />
      <img
        src={`${base}.png`}
        alt={decorative ? '' : alt}
        aria-hidden={decorative ? true : undefined}
        loading={loading}
        decoding="async"
        width={width}
        height={height}
        className={className}
      />
    </picture>
  )
}
