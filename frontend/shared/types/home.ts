export type SocialIconName = 'habr' | 'github' | 'telegram'

export interface LinkItem {
  label: string
  href: string
  id?: string | null
  newTab: boolean
}

export interface SocialLink extends LinkItem {
  icon: SocialIconName
}

export interface HeroContent {
  heading: string[]
  subtitle: string[]
  handle?: LinkItem | null
  socials: SocialLink[]
  action?: LinkItem | null
  id: string
  canvasId?: string | null
  node?: string | null
  contentNode?: string | null
  animated: boolean
}

export interface Publication {
  id: number
  imageUrl: string
  accentColor: string
  preheaderColor: string
  preheaderText: string | null
  type: string
  platform: string
  title: string
  linkText: string
  url: string
}

export interface FooterContent {
  label: string
  links: LinkItem[]
  node?: string | null
}

export interface HomeContent {
  hero: HeroContent
  footer: FooterContent
}
