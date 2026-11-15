interface AnnotationTagProps {
  label: string
  colorVar: string
}

export function AnnotationTag({ label, colorVar }: AnnotationTagProps) {
  return (
    <span className="annotation-tag" style={{ color: colorVar }}>
      {label}
    </span>
  )
}
