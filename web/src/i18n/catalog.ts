/** Portuguese copy. Keys are stable and covered by the catalog test. */
import type { ModelUse } from "../api/client.ts";
import type { components } from "../api/schema.d.ts";

type Schemas = components["schemas"];
type EventTypeCode = Schemas["EventSummaryOut"]["event_type"];
type RegionCode = Schemas["EventSummaryOut"]["region"];
type EnrollmentCode = Schemas["EventSummaryOut"]["enrollment_status"];
type CertificationCode = NonNullable<Schemas["EventSummaryOut"]["certifications"]>[number];
type CompetitionCode = NonNullable<Schemas["EventSummaryOut"]["competitions"]>[number];
type SourceCode = Schemas["ScrapeRunOut"]["source_id"] | "search_discovery";
type RunStatusCode = Schemas["ScrapeRunOut"]["status"];
type RejectionCode = Schemas["RejectionOut"]["reason"];
type JobStatusCode = Schemas["JobStateOut"]["status"];
type JobKindCode = Schemas["JobStateOut"]["kind"];
type SubmissionStatusCode = Schemas["SubmissionOut"]["status"];

export const catalog = {
  title: "Calendário de corridas",
  crashed:
    "Esta página falhou. Recarrega-a. Se voltar a falhar, permite os dados deste site no navegador ou desativa as extensões que alteram páginas.",
  search: "Pesquisar",
  minKm: "Distância mínima",
  maxKm: "Distância máxima",
  minElev: "Desnível mínimo",
  tabRoad: "Estrada",
  tabTrail: "Trail",
  tabAll: "Todas",
  viewList: "Lista",
  viewCard: "Cartões",
  viewCalendar: "Calendário",
  viewMap: "Mapa",
  regionMainland: "Continente",
  regionMadeira: "Madeira",
  regionAzores: "Açores",
  regionAll: "Todas as regiões",
  enrollment: "Inscrições",
  detail: "Prova",
  results: "Resultados",
  logistics: "Logística",
  calendar: "Prazos",
  subscribe: "Subscrever calendário",
  tracked: "Acompanhamento",
  addAthlete: "Adicionar atleta",
  apiKey: "Chave da API",
  save: "Guardar",
  missingCoords: "Provas sem coordenadas",
  nearMe: "Perto de mim",
  useLocation: "Usar a minha localização",
  municipality: "Concelho",
  wholeRegion: "Ver região toda",
  away: "a",
  empty: "Sem provas para estes filtros.",
  km: "km",
  elevation: "Desnível",
  price: "Preço",
  open: "Abertas",
  closing: "A fechar",
  opening: "A abrir",
  district: "Distrito",
  month: "Mês",
  year: "Ano",
  day: "Dia",
  hour: "Hora",
  minute: "Minutos",
  period: "Ano e mês",
  choose: "Escolher",
  anyYear: "Qualquer ano",
  anyMonth: "Todo o ano",
  certification: "Certificação",
  cutoff: "Tempo limite",
  aid: "Abastecimentos",
  itra: "ITRA",
  utmb: "UTMB",
  gpx: "GPX",
  timeline: "Janelas de inscrição",
  openingSoon: "A abrir em breve",
  closingWeek: "A fechar esta semana",
  races: "Provas",
  totalKm: "Quilómetros",
  podiums: "Pódios",
  pace: "Ritmo",
  minutes: "min",
  soldOut: "Esgotado",
  distance5k: "5 km",
  distanceUnder10k: "Menos de 10 km",
  distance10k: "10 km",
  distance15k: "15 km",
  distanceHalf: "Meia maratona",
  distanceMarathon: "Maratona",
  distanceOtherRoad: "Outra distância",
  distanceShortTrail: "Trail curto",
  distanceLongTrail: "Trail longo",
  distanceUltra: "Ultra",
  distance100k: "100 km+",
  distanceVertical: "KM vertical",
  modalityWalk: "Caminhada",
  modalityCross: "Corta-mato",
  modalityTrack: "Atletismo",
  modalityOcr: "Obstáculos",
  weekend: "Este fim de semana",
  next30: "Próximos 30 dias",
  thisMonth: "Este mês",
  seeRaces: "Ver",
  youth: "Jovens",
  priceMax: "Preço máximo",
  hasResults: "Com resultados",
  sort: "Ordenar",
  sortDate: "Data",
  sortDateDesc: "Mais recentes",
  sortDistance: "Distância",
  sortPrice: "Preço",
  sortName: "Nome",
  sortNear: "Mais perto",
  raceOne: "prova",
  raceMany: "provas",
  foundOne: "1 prova encontrada",
  foundMany: "provas encontradas",
  showing: "A mostrar",
  of: "de",
  loadMore: "Ver mais provas",
  register: "Inscrever",
  signUpUntil: "Inscrições até",
  circuitOne: "Circuito",
  circuitMany: "Circuitos",
  circuitsByLine: "Circuitos (um por linha)",
  photoBy: "Foto",
  photoCredits: "Créditos das fotografias",
  sourceCode: "Código-fonte (AGPL-3.0)",
  photoCreditsHelp:
    "As fotografias vêm do Wikimedia Commons, com licenças que permitem o seu uso. Foram recortadas e reduzidas. Mostram o concelho, e não o percurso da prova.",
  photoOriginal: "original",
  official: "Página oficial",
  regulation: "Regulamento",
  addCalendar: "Adicionar ao calendário",
  share: "Partilhar",
  favourite: "Favorita",
  disclaimer: "Confirma os dados junto do organizador.",
  editions: "Outras edições",
  bagDrop: "Guarda-volumes",
  showers: "Chuveiros",
  shuttle: "Transporte",
  meal: "Refeição",
  tshirt: "T-shirt",
  medal: "Medalha",
  agenda: "A minha agenda",
  browserOnly: "Guardadas apenas neste navegador.",
  exportCalendar: "Exportar calendário (.ics)",
  remove: "Remover",
  removeAll: "Remover todas",
  confirm: "Confirmar",
  cancel: "Cancelar",
  filters: "Filtros",
  loading: "A carregar provas…",
  noAnswer: "Sem resposta",
  skipToContent: "Saltar para o conteúdo",
  moderateFailed: "Não foi possível guardar a decisão.",
  requiredHelp: "Os campos com * são obrigatórios.",
  prefillLabel: "Endereço da página da prova",
  prefillHelp:
    "Cola o endereço da página oficial ou de inscrição. Lemos a página e preenchemos o que encontrarmos.",
  prefillButton: "Preencher",
  prefillReading: "A ler a página…",
  prefillOk: "Preenchido a partir da página. Confirma os dados antes de enviar.",
  prefillByModel:
    "Alguns dados foram lidos por um modelo de linguagem. Confirma-os antes de enviar.",
  prefillNoRace: "Não encontrámos uma prova futura nesta página. Preenche os dados à mão.",
  prefillUnavailable: "Não foi possível abrir esta página.",
  prefillBadUrl: "Escreve um endereço que comece por http:// ou https://.",
  prefillBusy: "Demasiados pedidos. Tenta outra vez daqui a um minuto.",
  errorLoad: "Não foi possível carregar as provas.",
  retry: "Tentar novamente",
  guide: "Guia do atleta",
  news: "Notícias",
  ops: "Estado",
  submit: "Submeter prova",
  copied: "Ligação copiada",
  allDistricts: "Todos os distritos",
  prevMonth: "Mês anterior",
  nextMonth: "Mês seguinte",
  surface: "Superfície",
  maxAltitude: "Altitude máx.",
  maxParticipants: "Limite participantes",
  courseMap: "Mapa do percurso",
  federated: "Federados",
  insurance: "Seguro",
  opsTitle: "Estado das fontes",
  consoleTitle: "Consola do operador",
  administration: "Administração",
  administrationShort: "Admin",
  tabSummary: "Resumo",
  tabDecisions: "Por rever",
  tabCrawl: "Recolha",
  tabModels: "Modelos",
  waiting: "À espera de uma decisão",
  waitingNone: "Nada à espera.",
  failures: "Falhas recentes",
  failuresNone: "Sem falhas recentes.",
  seeCrawl: "Ver a recolha",
  submissionsNone: "Nenhuma submissão.",
  editShort: "Editar",
  backToList: "Voltar à lista",
  modelsHelp:
    "Cada utilização tem o seu modelo, a sua chave e o seu limite diário. Uma alteração vale a partir da chamada seguinte.",
  modelsNoVault:
    "O servidor não tem SETTINGS_KEY, por isso não pode guardar chaves. As do ficheiro .env continuam a servir.",
  modelsError: "Não foi possível ler os modelos.",
  useWorker: "Recolha",
  useWorkerHelp: "Lê cada página de prova nova ou alterada: arruma nomes e completa o que falta.",
  useAnalysis: "Regulamento",
  useAnalysisHelp: "Lê o regulamento de uma prova quando o pedes na página de edição.",
  usePrefill: "Pré-preenchimento",
  usePrefillHelp: "Lê a página que um visitante cola em “Submeter prova”.",
  useResults: "Resultados",
  useResultsHelp:
    "Diz ao Skadi que coluna de uma lista de resultados tem o nome e o tempo. Só vê os títulos e a forma dos valores, nunca um nome.",
  provider: "Fornecedor",
  model: "Modelo",
  dailyBudget: "Chamadas por dia",
  modelKey: "Chave de API",
  modelKeyKept: "Guardada. Escreve só para a trocar",
  modelKeyEnvironment: "Vem do ficheiro .env. Escreve para usar outra",
  modelKeyNeeded: "Obrigatória para este fornecedor",
  modelReady: "Pronto",
  modelOff: "Sem chave",
  callsToday: "Hoje",
  fromInterface: "Escolhido aqui",
  fromEnvironment: "Do ficheiro .env",
  modelEndpoint:
    "O ficheiro .env usa um endereço próprio. Guardar aqui passa a usar o fornecedor escolhido.",
  modelKeyUnreadable:
    "A chave guardada não pode ser lida com a SETTINGS_KEY atual. Está em uso a do ficheiro .env.",
  modelTest: "Testar",
  modelTestHelp: "O teste gasta uma chamada.",
  modelTesting: "A perguntar ao modelo…",
  modelAnswered: "Respondeu em",
  modelReset: "Repor o .env",
  modelResetConfirm: "Apagar a escolha e a chave",
  modelSaved: "Guardado.",
  problemKeyNeeded: "Este fornecedor precisa de uma chave.",
  problemVault: "O servidor não tem SETTINGS_KEY, por isso não pode guardar a chave.",
  database: "Base de dados",
  eventsTotal: "Total de provas",
  sources: "Fontes",
  source: "Fonte",
  lastSuccess: "Último sucesso",
  seen: "Vistas",
  created: "Novas",
  turnedDown: "Páginas rejeitadas",
  queries: "Pesquisas",
  triggerSync: "Iniciar sincronização",
  syncQueued: "Sincronização em fila",
  jobs: "Tarefas recentes",
  runs: "Execuções recentes",
  discoveryRuns: "Execuções da descoberta",
  candidates: "Candidatas",
  submissions: "Submissões",
  duplicates: "Possíveis duplicados",
  duplicatesHelp:
    "Escolhe a prova que fica. A outra passa a apontar para ela, e não é possível desfazer.",
  duplicatesNone: "Nenhum par por decidir.",
  duplicatesError: "Não foi possível carregar os pares.",
  review: "Provas a rever",
  reviewHelp:
    "Próximas provas sem distâncias ou preços, ou com dados lidos por um modelo. Abre a prova para ver, ou corrige-a.",
  reviewNone: "Nada por rever.",
  reviewError: "Não foi possível carregar a lista.",
  reviewOpen: "Abrir",
  reviewFix: "Corrigir",
  reviewModel: "Lido por",
  lacksDistances: "Sem distâncias",
  lacksPrices: "Sem preços",
  lacksStartPlace: "Sem local de encontro",
  lacksRegulation: "Sem regulamento",
  duplicateStrong: "Quase certo",
  duplicateDoubt: "Por confirmar",
  keepThis: "Ficar com esta",
  confirmMerge: "Confirmar junção",
  differentRaces: "São provas diferentes",
  mergeBusy: "Está a decorrer uma sincronização. Tenta de novo daqui a uns minutos.",
  approve: "Aprovar",
  reject: "Rejeitar",
  submitTitle: "Submeter uma prova",
  submitIntro: "Sugere uma corrida ou trail em Portugal para revisão.",
  raceName: "Nome da prova",
  startDate: "Data",
  eventType: "Modalidade",
  regionLabel: "Região",
  officialUrl: "Página oficial (URL)",
  registrationUrl: "Inscrições (URL)",
  regulamentoUrl: "Regulamento (URL)",
  guiaUrl: "Guia do atleta (URL)",
  organizer: "Organizador",
  notes: "Notas",
  submitButton: "Enviar submissão",
  submitOk: "Submissão registada para revisão.",
  submitError: "Não foi possível enviar a submissão.",
  submitDuplicate: "Esta prova já está no calendário.",
  submitName: "O nome precisa de 3 a 300 caracteres.",
  noLimit: "Sem limite",
  noPriceLimit: "Sem limite (€)",
  anyStatus: "Qualquer estado",
  anyCertification: "Qualquer certificação",
  enrollmentUpcoming: "Agendada",
  enrollmentUnconfirmed: "Por confirmar",
  enrollmentCancelled: "Cancelada",
  enrollmentCompleted: "Realizada",
  climb: "Desnível positivo",
  descent: "Desnível negativo",
  raceDistance: "Distância",
  start: "Partida",
  until: "até",
  moreRaces: "mais",
  never: "Nunca",
  online: "Operacional",
  from: "desde",
  theme: "Tema",
  themeSystem: "sistema",
  themeLight: "claro",
  themeDark: "escuro",
  mainMenu: "Menu principal",
  clearAll: "Limpar tudo",
  removeFilter: "Remover filtro",
  groupPlace: "Local",
  groupDistance: "Distância e desnível",
  groupWhen: "Quando",
  groupPrice: "Preço e inscrição",
  groupMore: "Mais filtros",
  circuit: "Circuito",
  anyCircuit: "Qualquer circuito",
  placeExample: "Ex.: Sintra",
  searchExample: "Nome, organizador ou local",
  modality: "Modalidade",
  region: "Região",
  radius: "Raio",
  pageTitle: "Provas em Portugal",
  placeUnknown: "Local por confirmar",
  withPast: "Incluir passadas",
  showPast: "Ver também provas passadas",
  deadlinesTitle: "Prazos de inscrição",
  deadlinesIntro: "Fases de inscrição das próximas provas.",
  deadlinesCut: "Há mais fases do que as que cabem aqui. Usa os filtros para ver as restantes.",
  deadlinesFiltered: "Só as provas que correspondem aos teus filtros.",
  subscribeDeadlines: "Subscrever prazos",
  downloadIcs: "Descarregar .ics",
  noneClosing: "Nenhuma inscrição fecha nos próximos 7 dias.",
  noneOpening: "Nenhuma inscrição abre nos próximos 14 dias.",
  openNow: "Outras inscrições abertas",
  noneOpen: "Sem outras inscrições abertas.",
  opensOn: "Abre a",
  closesOn: "Fecha a",
  length: "Extensão",
  meetingPlace: "Local de encontro",
  locality: "Localidade",
  openMap: "Abrir no Google Maps",
  placeFromRules:
    "O local exato de partida ou de encontro pode mudar com a distância. Confirma-o no regulamento.",
  errorDeadlines: "Não foi possível carregar os prazos.",
  errorRace: "Não foi possível carregar a prova.",
  errorHealth: "Não foi possível ler o estado do serviço.",
  raceMissing: "Prova não encontrada",
  raceMissingHelp: "A prova pode ter mudado de nome ou sido retirada pela fonte.",
  pageMissing: "Página não encontrada",
  backToRaces: "Ver provas",
  agendaEmpty: "Ainda não guardaste provas. Usa o botão Favorita na página de uma prova.",
  distances: "Distâncias",
  bibPickup: "Levantamento de dorsais",
  gear: "Material obrigatório",
  refund: "Reembolso e transferência",
  lastFullSync: "Última sincronização completa",
  noSourceYet: "Ainda nenhuma fonte foi lida.",
  pages: "Páginas",
  cards: "Lidas",
  countersHelp:
    "Lidas: entradas encontradas nas páginas. Vistas: provas válidas. Novas: provas que ainda não existiam.",
  allSources: "Todas as fontes",
  syncFailed: "Não foi possível pedir a sincronização.",
  signOut: "Sair",
  signOutFailed: "Não foi possível sair. Tenta de novo.",
  signIn: "Entrar",
  loginHelp: "Este catálogo é só para quem tem conta.",
  loginFailed: "O início de sessão não foi concluído. Tenta de novo.",
  loginNoAccess: "A tua conta não tem acesso a este catálogo. Fala com quem o gere.",
  errorLogin: "Não foi possível saber se tens sessão iniciada.",
  account: "Conta",
  admin: "Administrador",
  operator: "Operador",
  reader: "Leitor",
  operatorOnly: "Só um operador pode corrigir provas.",
  adminOnly: "Só um administrador pode ver esta página.",
  copy: "Copiar",
  copiedText: "Copiado",
  copyFailed: "Não foi possível copiar. Seleciona o texto e copia-o.",
  factorTitle: "Segundo fator",
  factorNeeded:
    "A tua função precisa de um segundo fator em cada entrada: uma aplicação de autenticação ou uma chave de acesso.",
  factorOptional:
    "Na tua função é opcional. Protege a conta mesmo que alguém descubra a palavra-passe.",
  factorOpen: "Gerir segundo fator",
  factorPlace: "Abre a página de início de sessão, que pode pedir-te a palavra-passe outra vez.",
  securityTitle: "Segundo fator",
  securityBack: "Voltar ao calendário",
  securityError: "Não foi possível ler o teu segundo fator.",
  securityWho: "Estás a gerir a conta",
  securityHelp:
    "O segundo fator confirma que és tu, além da palavra-passe. É obrigatório para operadores e administradores e opcional para leitores.",
  securityFailed: "Não foi possível concluir o pedido. Tenta outra vez.",
  securityTooMany: "Demasiadas tentativas. Espera 10 minutos.",
  securityCancel: "Cancelar",
  appTitle: "Aplicação de autenticação",
  appHelp:
    "Uma aplicação no telemóvel, por exemplo Google Authenticator ou Aegis, mostra um código novo a cada 30 segundos.",
  appOn: "Ligada desde",
  appOff: "Não está ligada",
  lastUsed: "última utilização:",
  appSetUp: "Ligar aplicação",
  appNewPhone: "Mudar de telemóvel",
  appRemove: "Desligar",
  appSetUpDone: "Aplicação ligada. O código antigo, se havia um, deixou de funcionar.",
  appRemoved: "Aplicação desligada.",
  setupOpen: "Abre a aplicação de autenticação no telemóvel e escolhe adicionar uma conta.",
  setupScan: "Lê este código com a câmara.",
  setupQr: "Código QR para a aplicação de autenticação",
  setupType:
    "Não consegues ler o código, por exemplo porque estás no próprio telemóvel? Escolhe na aplicação a opção de escrever a chave e usa estes dados. Os espaços não contam.",
  setupKey: "Chave",
  setupName: "Conta:",
  setupKind: "Tipo:",
  setupKindTime: "baseada no tempo, 6 algarismos, 30 segundos",
  setupCode: "Escreve o código que a aplicação mostra agora.",
  setupDone: "Ligar",
  codeOfApp: "Código da aplicação",
  codeOfMail: "Código do e-mail",
  codeWrong: "O código não está certo ou já foi usado. Espera pelo próximo ou pede outro.",
  gateTitle: "Confirma que és tu",
  gateMail: "Enviámos um código para o teu e-mail. É válido durante 5 minutos.",
  gateMailAgain: "Enviar outro código",
  gateFactor: "Para mudar o segundo fator, usa primeiro o que tens agora.",
  gatePasskey: "Usar chave de acesso",
  gateLost: "Perdeste-o? Pede a um administrador que o reponha.",
  gateSend: "Continuar",
  passkeyTitle: "Chaves de acesso",
  passkeyHelp:
    "Confirmas com a impressão digital, o rosto ou uma chave física, sem escrever um código.",
  passkeyNone: "Não tens nenhuma",
  passkeyName: "Nome da nova chave",
  passkeyNameHint: "Telemóvel",
  passkeyAdd: "Adicionar chave",
  passkeyRemove: "Remover",
  passkeyAdded: "Chave de acesso adicionada.",
  passkeyRemoved: "Chave de acesso removida.",
  passkeyNameTaken: "Já tens uma chave de acesso com este nome.",
  passkeyStopped: "A chave de acesso não foi usada. Tenta outra vez.",
  passkeyUnknown: "Este navegador não permite adicionar chaves de acesso.",
  calendarLinks: "Ligações de calendário",
  calendarLinksHelp:
    "Cada calendário que subscreves tem um endereço secreto. Se o apagares, o calendário deixa de se atualizar.",
  calendarLinksNone: "Ainda não subscreveste nenhum calendário.",
  calendarLinksError: "Não foi possível ler as ligações de calendário.",
  calendarLinksFull: "Já tens demasiadas ligações de calendário. Apaga uma na tua página:",
  calendarLinkFailed: "Não foi possível criar a ligação. Tenta de novo ou vê a tua página:",
  calendarAddress: "Endereço do calendário",
  calendarAddressHelp:
    "Guarda-o já, porque só aparece uma vez. Quem o tiver pode ler este calendário. Podes apagá-lo na página da conta.",
  calendarOpen: "Abrir no calendário",
  tabAccess: "Acessos",
  tabPeople: "Pessoas",
  peopleTitle: "Quem tem acesso",
  peopleError: "Não foi possível ler a lista de pessoas.",
  personYou: "És tu",
  personLocked: "Palavra-passe bloqueada",
  personNoRole: "Sem acesso",
  personLastLogin: "Última entrada:",
  personNeverLogin: "Nunca entrou",
  personRole: "Função",
  personRoleSave: "Guardar função",
  personLink: "Enviar ligação de acesso",
  personLinkHelp:
    "A ligação de acesso vai por e-mail e serve para a pessoa escolher a palavra-passe. Tu nunca a vês.",
  personLock: "Bloquear palavra-passe",
  personLockHelp:
    "Bloqueia a palavra-passe se achares que alguém entrou na conta de outra pessoa. A sessão acaba logo e a pessoa recebe uma ligação para escolher outra.",
  personRemove: "Remover",
  personFactor: "Repor segundo fator",
  personFactorHelp:
    "Se alguém perdeu o telemóvel ou a chave de acesso, repõe o segundo fator. A pessoa recebe um e-mail e liga um novo. Só o podes fazer até 10 minutos depois de entrares com a palavra-passe.",
  personFactorDone: "Segundo fator removido. A pessoa foi avisada por e-mail.",
  personFactorNotTold: "Segundo fator removido, mas o e-mail não foi enviado. Avisa a pessoa.",
  signInAgain: "Entrar de novo",
  confirmAgain: "Confirmar",
  personRoleDone: "Função guardada. A pessoa tem de voltar a entrar.",
  personRemoved: "Pessoa removida.",
  personLinkSent: "Ligação enviada. É válida até",
  personLinkFailed: "O e-mail não foi enviado. Tenta outra vez.",
  personLockedLinkFailed:
    "A palavra-passe está bloqueada, mas o e-mail não foi enviado. Envia a ligação de acesso outra vez.",
  inviteTitle: "Convidar alguém",
  inviteHelp:
    "A pessoa recebe um e-mail, escolhe a palavra-passe e só então tem conta. O convite é válido durante 14 dias.",
  inviteName: "Nome",
  inviteUsername: "Nome para entrar",
  inviteUsernameHelp: "Letras minúsculas sem acentos, algarismos, ponto, hífen ou _",
  inviteEmail: "E-mail",
  inviteSend: "Enviar convite",
  inviteSent: "Convite enviado.",
  inviteFailed: "O convite foi criado, mas o e-mail não foi enviado. Tenta outra vez na lista.",
  roleReaderHelp: "Leitor: vê o calendário e submete provas.",
  roleOperatorHelp: "Operador: também corrige provas e gere a recolha. Precisa de segundo fator.",
  roleAdminHelp: "Administrador: também gere pessoas, acessos e modelos. Precisa de segundo fator.",
  invitations: "Convites",
  invitationsNone: "Ainda não convidaste ninguém.",
  invitationsError: "Não foi possível ler os convites.",
  invitationSent: "Enviado, válido até",
  invitationFailed: "O e-mail falhou",
  invitationExpired: "Expirou em",
  invitationAccepted: "Aceite em",
  invitationAgain: "Enviar de novo",
  invitationCancel: "Cancelar",
  invitationDelete: "Apagar",
  invitationBy: "por",
  linkInviteTitle: "Convite para o calendário",
  linkPasswordTitle: "Escolhe a tua palavra-passe",
  linkHello: "Olá,",
  linkUsername: "O teu nome para entrar é",
  linkPassword: "Palavra-passe",
  linkPasswordHelp:
    "Pelo menos 12 caracteres. Três ou quatro palavras ao acaso são fáceis de lembrar e difíceis de adivinhar.",
  linkShow: "Mostrar",
  linkHide: "Esconder",
  linkSecondFactor:
    "Quando entrares, vais precisar também de uma aplicação de autenticação no telemóvel, por exemplo Google Authenticator ou Aegis.",
  linkSave: "Guardar palavra-passe",
  linkDone: "A tua palavra-passe está guardada. Já podes entrar.",
  linkInvalid:
    "Esta ligação já não funciona: foi usada, cancelada ou expirou. Pede outra a quem gere o calendário.",
  linkError: "Não foi possível abrir a ligação.",
  problemPersonExists: "Já há uma pessoa com este nome para entrar.",
  problemAddressInUse: "Já há uma pessoa com este e-mail.",
  problemInvitationOpen: "Esta pessoa já tem um convite por aceitar. Vê a lista de convites.",
  problemOwnAccount: "Não podes mudar o teu próprio acesso. Pede a outro administrador.",
  problemLastAdmin: "Tem de haver sempre um administrador.",
  problemNoPerson: "Esta pessoa já não está na lista.",
  problemPeopleDown: "A lista de pessoas não responde. Tenta daqui a pouco.",
  problemPeopleElsewhere: "As pessoas são geridas no servidor de início de sessão.",
  problemEasyPassword: "Esta palavra-passe é fácil de adivinhar. Escolhe outra mais longa.",
  problemLoginTooOld: "Entraste há mais de 10 minutos. Entra de novo e repete o pedido.",
  problemFactorStays: "O segundo fator não foi removido. Tenta daqui a pouco.",
  problemTooMany: "Demasiadas tentativas. Espera um minuto.",
  tokens: "Chaves e ligações ativas",
  tokensNone: "Nenhuma chave ativa.",
  tokensError: "Não foi possível ler as chaves.",
  tokenNew: "Nova chave para um programa",
  tokenHelp:
    "Um programa envia a chave no cabeçalho “Authorization: Bearer”. A chave só aparece uma vez.",
  tokenName: "Nome do programa",
  tokenOperator: "Pode alterar o catálogo",
  tokenAdd: "Criar chave",
  tokenFailed: "Não foi possível criar a chave.",
  tokenSecret: "Chave nova",
  tokenDelete: "Apagar",
  tokenDeleteConfirm: "Confirmar",
  tokenDeleteFailed: "Não foi possível apagar.",
  tokenCalendar: "Calendário",
  tokenProgram: "Programa",
  tokenUsed: "Usada em",
  tokenUnused: "Nunca usada",
  errorOps: "Não foi possível ler a consola.",
  showMap: "Mostrar mapa",
  mapNotice: "O mapa pede imagens a openstreetmap.org, que fica a saber o teu endereço IP.",
  errors: "Erros",
  shareFailed: "Copia o endereço",
  viewAs: "Ver como",
  placeHint: "Escolhe um concelho ou usa a tua localização para aplicar o raio.",
  placeError: "Não foi possível obter a tua localização.",
  noPlace: "Nenhum concelho com esse nome.",
  refreshing: "A atualizar…",
  noRaceInMonth: "Sem provas neste mês.",
  allMonth: "Ver o mês todo",
  aboutRace: "Sobre a prova",
  edition: "Edição",
  countsFor: "Conta para",
  timing: "Cronometragem",
  chipTiming: "Tempo por chip",
  pacers: "Marcadores de ritmo",
  minAge: "Idade mínima",
  years: "anos",
  yes: "Sim",
  no: "Não",
  unknown: "Não se sabe",
  editRace: "Corrigir prova",
  editHelp:
    "O que corrigires fica fixado: as fontes deixam de o alterar. Podes soltar cada campo para voltar a seguir a fonte.",
  editDistancesHelp:
    "Ao corrigir uma distância, ficam fixados todos os seus dados e fases de inscrição.",
  raceStatus: "Estado da prova",
  lastDay: "Último dia",
  youthRace: "Para jovens",
  links: "Ligações",
  distanceTitle: "Nome da distância",
  newDistance: "Nova distância",
  addDistance: "Adicionar distância",
  removeDistance: "Remover distância",
  shownToReaders: "Visível",
  hidden: "escondida",
  phaseName: "Nome da fase",
  addPhase: "Adicionar fase",
  lockHeld: "Fixado. Soltar",
  lockReleased: "Vai seguir a fonte. Anular",
  saveChanges: "Guardar alterações",
  savedChanges: "Alterações guardadas.",
  unsaved: "Há alterações por guardar.",
  backToRace: "Ver prova",
  analysisTitle: "Ler o regulamento",
  analysisHelp:
    "Um modelo de linguagem lê o regulamento e propõe dados. Escolhe o que aceitas e confirma com o documento. Nada é guardado antes de guardares as alterações.",
  analysisReading: "A ler o regulamento. Pode demorar um minuto…",
  analysisNothing: "O regulamento não acrescenta nada ao que já está guardado.",
  analysisTruncated: "O documento é longo e só o início foi lido.",
  regulationPdf: "Regulamento em PDF (até 10 MB)",
  readPdf: "Ler PDF",
  readLink: "Ler a ligação guardada",
  acceptTicked: "Pôr no formulário",
  tickAll: "Escolher tudo",
  problemDuplicate: "Já existe uma prova com este nome, dia e concelho.",
  problemDistance: "A prova já tem uma distância com este nome.",
  problemPhases: "Duas fases da mesma distância têm o mesmo nome.",
  problemDates: "O último dia é anterior ao primeiro.",
  problemUrl: "Uma das ligações não é um endereço http ou https.",
  problemPii: "Os textos não podem ter emails nem números de telefone.",
  problemPdf: "O ficheiro não é um PDF até 10 MB.",
  problemNoText: "O documento não tem texto. Pode ser uma digitalização.",
  problemNoDocument: "A prova não tem ligação para o regulamento.",
  problemFetch: "Não foi possível abrir a ligação do regulamento.",
  problemBudget: "O limite diário do modelo foi atingido. Tenta amanhã.",
  problemModel: "O modelo não deu uma resposta útil. Tenta de novo.",
  problemOff: "O servidor não tem um modelo configurado.",
  problemOther: "Não foi possível concluir o pedido. Confirma os valores.",
  subUltra: "Ultra trail",
  subSky: "Skyrunning",
} as const;

export type MessageKey = keyof typeof catalog;

export function t(key: MessageKey): string {
  return catalog[key];
}

const distances: Record<string, MessageKey> = {
  "5k": "distance5k",
  under_10k: "distanceUnder10k",
  "10k": "distance10k",
  "15k": "distance15k",
  half_marathon: "distanceHalf",
  marathon: "distanceMarathon",
  other_road: "distanceOtherRoad",
  short_trail: "distanceShortTrail",
  long_trail: "distanceLongTrail",
  ultra_trail: "distanceUltra",
  "100k_plus": "distance100k",
  vertical_km: "distanceVertical",
  walk: "modalityWalk",
};

// The codes come from the API document. A code without a label does not compile.
const regions: Record<RegionCode, MessageKey> = {
  mainland: "regionMainland",
  madeira: "regionMadeira",
  azores: "regionAzores",
};

const enrollments: Record<EnrollmentCode, MessageKey> = {
  open: "open",
  opening_soon: "opening",
  closing_soon: "closing",
  sold_out: "soldOut",
  upcoming: "enrollmentUpcoming",
  unconfirmed: "enrollmentUnconfirmed",
  cancelled: "enrollmentCancelled",
  completed: "enrollmentCompleted",
};

const eventTypes: Record<EventTypeCode, MessageKey> = {
  road: "tabRoad",
  trail: "tabTrail",
  walk: "modalityWalk",
  cross_country: "modalityCross",
  track: "modalityTrack",
  ocr: "modalityOcr",
};

const certifications: Record<CertificationCode, string> = {
  ATRP: "ATRP",
  FPA_certified: "Homologada pela FPA",
  World_Athletics: "World Athletics",
  UTMB_Index: "UTMB Index",
  ITRA: "ITRA",
};

const competitions: Record<CompetitionCode, string> = {
  fpa_national_trail_ultra_endurance: "Campeonato Nacional de Trail Ultra Endurance",
  fpa_national_trail_ultra: "Campeonato Nacional de Trail Ultra",
  fpa_national_trail: "Campeonato Nacional de Trail",
  fpa_national_marathon: "Campeonato Nacional de Maratona",
  fpa_national_half_marathon: "Campeonato Nacional de Meia Maratona",
  fpa_national_road: "Campeonato Nacional de Estrada",
  fpa_national_cross_country: "Campeonato Nacional de Corta-Mato",
  atrp_national_trail_ultra_endurance: "Circuito Nacional de Trail Ultra Endurance",
  atrp_national_trail_ultra: "Circuito Nacional de Trail Ultra",
  atrp_national_trail: "Circuito Nacional de Trail",
  regional_championship: "Campeonato regional",
  regional_circuit: "Circuito regional",
};

const surfaces: Record<string, string> = {
  road: "Estrada",
  asphalt: "Asfalto",
  trail: "Trilho",
  dirt: "Terra batida",
  gravel: "Gravilha",
  sand: "Areia",
  track: "Pista",
  cobblestone: "Calçada",
};

const sources: Record<SourceCode, string> = {
  atrp: "ATRP",
  islands: "Provas das ilhas",
  lap2go: "Lap2Go",
  trilhoperdido: "Trilho Perdido",
  recordepessoal: "Recorde Pessoal",
  xistarca: "Xistarca",
  werun: "WeRun",
  runporto: "Runporto",
  maratonaclube: "Maratona Clube de Portugal",
  aaporto: "AA Porto",
  aaalgarve: "AA Algarve",
  adac: "AD Atletismo de Coimbra",
  aamadeira: "AA Madeira",
  fpatletismo: "Federação Portuguesa de Atletismo",
  all4running: "All4Running",
  portugal_running: "Portugal Running",
  aminhacorrida: "A Minha Corrida",
  acorrer: "Acorrer",
  stopandgo: "Stop and Go",
  racefinder: "Racefinder",
  search_discovery: "Descoberta por Pesquisa",
};

const runStatuses: Record<RunStatusCode, string> = {
  running: "A decorrer",
  success: "Sucesso",
  warning: "Com avisos",
  skipped: "Ignorada",
  error: "Erro",
  failed: "Interrompida",
};

const rejections: Record<RejectionCode, string> = {
  bad_url: "endereço inválido",
  denied: "site excluído",
  tier_1b_off: "fonte de uso privado desligada",
  personal_path: "página com dados pessoais",
  own_adapter: "site já lido por outra fonte",
  not_organizer: "rede social ou ficheiros",
  known: "já no catálogo",
  examined: "vista há pouco tempo",
  refused: "leitura recusada pelo site",
  fetch_failed: "sem resposta",
  not_html: "não é uma página",
  listing: "lista de várias provas",
  not_race: "não é uma corrida",
  no_date: "sem data",
  ambiguous_date: "várias datas",
  past: "prova passada",
  no_municipality: "sem concelho",
  foreign: "fora de Portugal",
  low_confidence: "pouca confiança",
  duplicate: "repetida",
  error: "erro de leitura",
};

const jobStatuses: Record<JobStatusCode, string> = {
  queued: "Em fila",
  running: "A decorrer",
  done: "Concluída",
  error: "Erro",
};

const jobKinds: Record<JobKindCode, string> = {
  full: "Sincronização completa",
  source: "Uma fonte",
  events: "Sincronização agendada",
  refresh: "Atualização de provas próximas",
};

const submissionStatuses: Record<SubmissionStatusCode, string> = {
  pending: "Pendente",
  approved: "Aprovada",
  rejected: "Rejeitada",
};

const views: Record<string, MessageKey> = {
  list: "viewList",
  card: "viewCard",
  calendar: "viewCalendar",
  map: "viewMap",
};

const sorts: Record<string, MessageKey> = {
  date: "sortDate",
  "-date": "sortDateDesc",
  distance_km: "sortDistance",
  price: "sortPrice",
  name: "sortName",
  near: "sortNear",
};

export const ENROLLMENT_CODES = Object.keys(enrollments);
export const CERTIFICATION_CODES = Object.keys(certifications);

export function distanceLabel(code: string): string {
  return text(distances, code);
}

export function regionLabel(code: string): string {
  return text(regions, code);
}

export function enrollmentLabel(code: string): string {
  return text(enrollments, code);
}

export function viewLabel(code: string): string {
  return text(views, code);
}

const statuses: Record<string, MessageKey> = {
  upcoming: "enrollmentUpcoming",
  unconfirmed: "enrollmentUnconfirmed",
  cancelled: "enrollmentCancelled",
  completed: "enrollmentCompleted",
};

export function statusLabel(code: string): string {
  return text(statuses, code);
}

const subDisciplines: Record<string, MessageKey> = {
  ...eventTypes,
  ultra_trail: "subUltra",
  skyrunning: "subSky",
  vertical_km: "distanceVertical",
};

export function subDisciplineLabel(code: string): string {
  return text(subDisciplines, code);
}

export function eventTypeLabel(code: string): string {
  return text(eventTypes, code);
}

export function sortLabel(code: string): string {
  return text(sorts, code);
}

const modelUses = {
  worker: ["useWorker", "useWorkerHelp"],
  analysis: ["useAnalysis", "useAnalysisHelp"],
  prefill: ["usePrefill", "usePrefillHelp"],
  results: ["useResults", "useResultsHelp"],
} as const satisfies Record<ModelUse, readonly [MessageKey, MessageKey]>;

const providers: Record<Schemas["ProviderOut"]["code"], string> = {
  gemini: "Google Gemini",
  anthropic: "Anthropic Claude",
  openai: "OpenAI",
};

/** Tell whether this version of the app knows a use. */
export function isModelUse(use: string): use is ModelUse {
  return Object.hasOwn(modelUses, use);
}

/** The name of a use, and what the model does in it. */
export function modelUseLabels(use: keyof typeof modelUses): { name: string; help: string } {
  const [name, help] = modelUses[use];
  return { name: t(name), help: t(help) };
}

export function providerLabel(code: string): string {
  return plain(providers, code);
}

export function certificationLabel(code: string): string {
  return plain(certifications, code);
}

/** Return the surface, or nothing when the source does not say. The API default is "mixed". */
export function surfaceLabel(code: string): string {
  return code === "mixed" ? "" : plain(surfaces, code);
}

export function competitionLabel(code: string): string {
  return plain(competitions, code);
}

export function sourceLabel(code: string): string {
  return plain(sources, code);
}

export function runStatusLabel(code: string): string {
  return plain(runStatuses, code);
}

export function rejectionLabel(code: string): string {
  return plain(rejections, code);
}

export function jobStatusLabel(code: string): string {
  return plain(jobStatuses, code);
}

export function jobKindLabel(code: string): string {
  return plain(jobKinds, code);
}

export function submissionStatusLabel(code: string): string {
  return plain(submissionStatuses, code);
}

export function foundLabel(total: number): string {
  if (total === 1) {
    return t("foundOne");
  }
  return `${total} ${t("foundMany")}`;
}

export function raceCount(total: number): string {
  return `${total} ${t(total === 1 ? "raceOne" : "raceMany")}`;
}

export function showingLabel(shown: number, total: number): string {
  return `${t("showing")} ${shown} ${t("of")} ${total}`;
}

function text(labels: Record<string, MessageKey>, code: string): string {
  const key = labels[code];
  return key ? t(key) : code;
}

function plain(labels: Record<string, string>, code: string): string {
  return labels[code] ?? code;
}
