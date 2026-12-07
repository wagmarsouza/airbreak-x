/* v15 - Learn Targets no 0401 (SX567-0401), sobre o v14 (ASV e ForHer). Fonte do payload; gerado por build_v15.py.
 * NAO FLASHAR sem decisao do usuario (R84). Provas: Fase1/findings/prova_learn_targets/ ; estado: KI_LEARN_TARGETS_401.json.
 * - lt_hook_mask        : no lugar do bl scrollbar_add_item do Mask (0x08062414): add original + item "Learn Targets >"
 *                         (botao de variavel ligado a ILE => so aparece no modo iVAPS); acao: ILE := 1 (liga o aprendizado)
 *                         e vai para a pagina 15.
 * - lt_create_pages     : no lugar do bl gui_create_menus de menu_controller_init (0x0806E28C): menus de fabrica +
 *                         tabela de paginas indireta de 17 entradas + paginas 15 "Learn Targets" e 16 "Targets Learnt".
 * - lt_default_page_hook: na acao de fabrica "ir para a pagina padrao" (0x08063C58): durante o aprendizado (ILE == 1)
 *                         a pagina padrao e a 15 (senao a tela de terapia cobre a pagina).
 * - lt_page_var_hook / lt_item_var_hook: em menu_controller_page_sync (0x0806E2F6 e 0x0806E314): com o resultado
 *                         valido esperando confirmacao (ZLS == 3) a pagina e a 16 "Targets Learnt" (Accept / Cancel),
 *                         como o 0204 faz na funcao equivalente (0x08047424). O 0401 de fabrica nao tem essa pagina e
 *                         por isso nada grava a confirmacao ZLC (medido: fica em ZLS = 3 para sempre).
 *                         O mesmo gancho desfaz o pedido do aviso "Calculating targets" quando o calculo acaba.
 * Os dialogos do fim (Calculating targets / Targets learned / Learn Targets failed) sao de FABRICA do 0401.
 * Botao "< Stop Learning": ZUI := 4 (cancelar, como no 0204) -> dialogo de fabrica (ver lt_stop_exec).
 * build_v15.py libera a opcao 9 (aprendizado) da var do estado do sistema ZRM, proibida no 0401 de fabrica.
 * Contador ZIT/ZIC em mm:ss (ver lt_time_text).
 * Enderecos de fabrica = patches/s10_0401_stubs.S do airbreak + decode desta sessao (mapa_401).
 */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

extern void *fw_malloc(unsigned size);
extern void fw_add_item(void *list, void *item);
extern void fw_gui_create_menus(void *menu, void *context);
extern void *fw_scrollbar_init(void *storage, void *context, int capacity, int title_str_id, int arg);
extern void *fw_page_action(void *storage, int page, int item);
extern void *fw_back_button(void *storage, int str_id, int is_back, void *action, int type);
extern void *fw_text_or_float(int var_id, int arg);
extern void *fw_numeric_var(void *storage, int var_id, int arg);
extern void *fw_static_string(void *storage, int str_id);
extern void *fw_setvar_action(void *storage, int var_id, int value);
extern void *fw_var_button(void *storage, int str_id, int flag, int var_id, void *action);
extern void fw_memcpy(void *dst, const void *src, unsigned size);
extern void fw_variable_set(int var_id, int value);
extern int fw_variable_get(int var_id);
extern int fw_snprintf(char *buf, int size, const char *fmt, ...);
extern void fw_item_draw_bg(void *self);                 /* 0x0806D55E */
extern void *fw_style_for_state(int state);              /* 0x0806B286 */
extern void fw_gui_set_color(int color);                 /* 0x0806A214 */
extern int fw_item_draw_icon(void *self, const void *icon, int x);   /* 0x0806E3C8 */
extern void fw_gui_set_text_mode(int mode);              /* 0x0806A21C */
extern void fw_gui_font_default(void);                   /* 0x0806B242 */
extern void fw_gui_set_text_align(int align);            /* 0x0806A220 */
extern int fw_item_height(void *self);                   /* 0x0806D47C */
extern void fw_gui_disp_string_at(const char *s, int x, int y);     /* 0x0806A23A */
extern int fw_language(void);                            /* 0x0806D160: indice do idioma atual */
extern void fw_static_draw(void *self, int str_id);      /* 0x08066014: desenho do item de texto fixo */
extern void fw_setvar_bit_clear(int index, int bit);     /* 0x0806710A: tabela 6, desliga um item da var-conjunto */
extern void fw_goto_default_page(void *unused);          /* 0x08063C52: acao de fabrica "ir para a pagina padrao" */

#define STOCK_PAGES   15
#define PAGE_SETTINGS 6
#define PAGE_LT       15
#define PAGE_LEARNT   16

#define VAR_PAGE 0x1BC
#define VAR_ITEM 0x1BD
#define VAR_ILE  0x21A   /* iVAPS LT (comando) */
#define VAR_ZLC  0x27C   /* confirmacao dos alvos */
#define VAR_ZLS  0x27B   /* estado do aprendizado: 3 = alvos validos, esperando confirmacao */
#define VAR_ZUM  0x2AB   /* menu clinico aberto */
#define VAR_SPM  0x2A8   /* aviso de status na tela: 2 = "Calculating targets" */
#define SET_ZPK  0x0F    /* indice (tabela 6) da var-conjunto ZPK = pedidos de aviso de status; item 1 = Calculating */
#define VAR_ZIT  0x1F8   /* Learning...   */
#define VAR_ZIC  0x1F7   /* Calculating... */
#define VAR_PHT  0x02F   /* Height cm */
#define VAR_PHI  0x030   /* Height in */
#define VAR_EPI  0x1E9   /* EPAP */
#define VAR_ZLP  0x1F0   /* PS do aprendizado */
#define VAR_WPM  0x1EA   /* Min PS */
#define VAR_WPA  0x1EB   /* Max PS */
#define VAR_ITX  0x1DD   /* Ti Max */
#define VAR_ITN  0x1DC   /* Ti Min */
#define VAR_TRIG 0x246
#define VAR_CYC  0x245
#define VAR_MASK 0x213
#define VAR_ZLR  0x148   /* Target Pt Rate aprendido */
#define VAR_ZLV  0x149   /* Target Va aprendido */

#define STR_HOME          0x00
#define STR_LEARN_TARGETS 37     /* item  */
#define STR_LT_TITLE      6      /* titulo "Learn Targets" */
#define STR_BACK          0x5E
#define STR_CANCEL        95
#define STR_ACCEPT        102
#define STR_EMPTY         0xDE

/* acao composta: mesmo formato das acoes de fabrica (objeto = { vtable }, executar no slot 2) */
static void lt_start_exec(void *self)
{
	(void)self;
	fw_variable_set(VAR_ILE, 1);
	fw_variable_set(VAR_PAGE, PAGE_LT);
	fw_variable_set(VAR_ITEM, 1);
}
static void (*const lt_start_vtable[4])(void *) = { 0, 0, lt_start_exec, 0 };

static void add_numeric(void *list, int var_id, int arg)
{
	void *s = fw_malloc(0x1c);
	if (s)
		fw_add_item(list, fw_numeric_var(s, var_id, arg));
}

/* Linha de contador em formato de tempo (como o item de tempo do 0204, formato "%02d:%02d").
 * O item numerico de fabrica do 0401 (ctor 0x0806645C; vtable 0x080F2BB8, 31 metodos; a classe-base em 0x080F2CF0 tem
 * metodos puros e NAO serve) devolve o texto do valor pelo metodo 25 (self, buf, size) a partir do valor guardado em
 * self+0x18; para ZIT/ZIC ele imprime 001958. Aqui o item e o de fabrica, com uma copia da vtable em RAM em que so o
 * metodo 25 e trocado: valor = (minutos << 8) | segundos  =>  "mm:ss". */
#define NUMERIC_VTABLE      ((void *const *)0x080F2BB8)
#define NUMERIC_VTABLE_LEN  31
#define VT_SLOT_VALUE_TEXT  25
static void lt_time_text(void *self, char *buf, int size)
{
	int v = *(int *)((u8 *)self + 0x18);
	fw_snprintf(buf, size, "%02d:%02d", (v >> 8) & 0xff, v & 0xff);
	buf[size - 1] = 0;
}

static void add_time(void *list, void **time_vtable, int var_id)
{
	void *s = fw_malloc(0x1c);
	if (!s)
		return;
	void **item = (void **)fw_numeric_var(s, var_id, 0);
	if (time_vtable)
		item[0] = time_vtable;
	fw_add_item(list, item);
}

/* ---- "< Stop Learning" (como no 0204) --------------------------------------------------------------------------
 * PARAR: o botao grava ZUI := 4, o comando de cancelar o Learn Targets que o 0204 usa nesse mesmo botao; o firmware
 * abre o dialogo de fabrica "Cancel Learn Targets?  No / Yes" e, com Yes, encerra o aprendizado (estado do sistema 9
 * -> 1, pressao a zero). Isso so funciona porque build_v15.py libera a opcao 9 da var do estado do sistema ZRM
 * (perm_mask 0xDFF -> 0xFFF, como no 0204): no 0401 de fabrica essa opcao e proibida, o sistema entra no aprendizado
 * mas se considera parado, e nada o tira de la (medido; ver KI_LEARN_TARGETS_401.json).
 * ROTULO: o 0401 nao tem a string "Stop Learning"; o botao e o back_button de fabrica (vtable 0x080F4094) com uma
 * copia da vtable em RAM em que so o metodo 4 (desenhar) e trocado por lt_stop_draw, que repete o desenho de fabrica
 * (0x08065622 / 0x0806564E / 0x0806E41E) com texto proprio. Traducoes = string 0x6E do 0204, mesma ordem de idiomas. */
#define VAR_ZUI           0x2A1
#define BACK_VTABLE       ((void *const *)0x080F4094)
#define BACK_VTABLE_LEN   20
#define VT_SLOT_DRAW      4
#define BACK_ICON         ((const void *)0x080F5230)
static const char *const lt_stop_text[7] = {
	"Stop Learning", "Arrêt mesure iVAPS", "Diag.mod. stoppen", "Stop rilevamento",
	"Detener aprendizaje", "Parar Reconhec.", "Stop leren"
};

static void lt_stop_exec(void *self)
{
	(void)self;
	fw_variable_set(VAR_ZUI, 4);
}
static void (*const lt_stop_vtable[4])(void *) = { 0, 0, lt_stop_exec, 0 };

static void lt_stop_draw(void *self)
{
	unsigned lang = (unsigned)fw_language();
	fw_item_draw_bg(self);
	fw_gui_set_color(*(int *)fw_style_for_state(*((u8 *)self + 8)));
	int x = fw_item_draw_icon(self, BACK_ICON, 0);
	fw_gui_set_text_mode(2);
	fw_gui_font_default();
	fw_gui_set_text_align(0x0c);
	fw_gui_disp_string_at(lt_stop_text[lang < 7 ? lang : 0], x + 5, fw_item_height(self) / 2);
}

static void add_stop(void *list)
{
	void **action = (void **)fw_malloc(8);
	void *s = fw_malloc(0x14);
	void **vt = (void **)fw_malloc(BACK_VTABLE_LEN * sizeof(void *));
	if (!action || !s || !vt)
		return;
	action[0] = (void *)lt_stop_vtable;
	action[1] = 0;
	fw_memcpy(vt, BACK_VTABLE, BACK_VTABLE_LEN * sizeof(void *));
	vt[VT_SLOT_DRAW] = (void *)lt_stop_draw;
	void **item = (void **)fw_back_button(s, STR_BACK, 1, action, 0x29);
	item[0] = vt;
	fw_add_item(list, item);
}

/* ---- pagina 16 "Targets Learnt" (como a pagina 17 do 0204, construida em 0x0803AB32..0x0803AC64) ---------------
 * Linhas do 0204: texto "Targets Learnt"; botao Accept (ZLC := 1); Height (cm / in); Target Pt Rate e Target Va
 * aprendidos (ZLR, ZLV); botao Cancel (ZUI := 4, o mesmo comando do Stop Learning).
 * O 0401 nao tem a string "Targets Learnt": a linha e o item de texto fixo de fabrica (vtable 0x080F41F4) com uma copia
 * da vtable em RAM em que so o metodo 4 (desenhar) e trocado; o desenho de fabrica e chamado com a string vazia (fundo
 * e linhas) e o texto proprio entra por cima. Traducoes = string 111 do 0204, mesma ordem de idiomas. */
#define STATIC_VTABLE      ((void *const *)0x080F41F4)
#define STATIC_VTABLE_LEN  20
static const char *const lt_learnt_text[7] = {
	"Targets Learnt", "iVAPS mesure cible", "Zieldaten erfasst", "Target rilevati",
	"Objetivos aprendidos", "Alvos Reconhecidos", "Doelen geleerd"
};

static void lt_learnt_draw(void *self)
{
	unsigned lang = (unsigned)fw_language();
	fw_static_draw(self, STR_EMPTY);
	fw_gui_disp_string_at(lt_learnt_text[lang < 7 ? lang : 0], 5, fw_item_height(self) / 2);
}

static void add_learnt_header(void *list)
{
	void *s = fw_malloc(0xc);
	void **vt = (void **)fw_malloc(STATIC_VTABLE_LEN * sizeof(void *));
	if (!s || !vt)
		return;
	fw_memcpy(vt, STATIC_VTABLE, STATIC_VTABLE_LEN * sizeof(void *));
	vt[VT_SLOT_DRAW] = (void *)lt_learnt_draw;
	void **item = (void **)fw_static_string(s, STR_EMPTY);
	item[0] = vt;
	fw_add_item(list, item);
}

/* Accept: confirma os alvos (ZLC := 1; o motor grava Target Pt Rate / Target Va e segue em terapia) e chama a acao de
 * fabrica "ir para a pagina padrao" (0x08063C52, a mesma que a terapia usa ao iniciar): sem isso a var de pagina continua
 * na 15 e a tela mostraria "Learning... 00:00" com a terapia ja em curso (medido na bancada v15k). A pagina NAO pode ser
 * um numero fixo: a 9 (tela de terapia do ASV) nao existe no ForHer e a troca para ela falhou (medido na rodada 35).
 * Nesse instante o contador ZIT ja e 0, entao o gancho lt_default_page_hook devolve a pagina de fabrica. */
static void lt_accept_exec(void *self)
{
	fw_variable_set(VAR_ZLC, 1);
	fw_goto_default_page(self);
}
static void (*const lt_accept_vtable[4])(void *) = { 0, 0, lt_accept_exec, 0 };

static void add_accept(void *list)
{
	void **action = (void **)fw_malloc(8);
	void *s = fw_malloc(0x14);
	if (!action || !s)
		return;
	action[0] = (void *)lt_accept_vtable;
	action[1] = 0;
	fw_add_item(list, fw_back_button(s, STR_ACCEPT, 0, action, 0x29));
}

static void add_setvar_button(void *list, int str_id, int is_back, int var_id, int value)
{
	void *a = fw_malloc(0xc);
	void *s = fw_malloc(0x14);
	if (!a || !s)
		return;
	fw_add_item(list, fw_back_button(s, str_id, is_back, fw_setvar_action(a, var_id, value), 0x29));
}

static void add_text(void *list, int var_id)
{
	void *item = fw_text_or_float(var_id, 0);
	if (item)
		fw_add_item(list, item);
}

static void add_back(void *list, int str_id, void *action)
{
	void *s = fw_malloc(0x14);
	if (s && action)
		fw_add_item(list, fw_back_button(s, str_id, 1, action, 0x29));
}

static void *goto_page(int page, int item)
{
	void *s = fw_malloc(8);
	return s ? fw_page_action(s, page, item) : 0;
}

static void *lt_page(void *context)
{
	void *s = fw_malloc(0x2c);
	if (!s)
		return 0;
	void *list = fw_scrollbar_init(s, context, 20, STR_LT_TITLE, 0);
	add_back(list, STR_BACK, goto_page(PAGE_SETTINGS, 0));
	void **tvt = (void **)fw_malloc(NUMERIC_VTABLE_LEN * sizeof(void *));
	if (tvt) {
		fw_memcpy(tvt, NUMERIC_VTABLE, NUMERIC_VTABLE_LEN * sizeof(void *));
		tvt[VT_SLOT_VALUE_TEXT] = (void *)lt_time_text;
	}
	add_time(list, tvt, VAR_ZIT);
	add_time(list, tvt, VAR_ZIC);
	add_numeric(list, VAR_PHT, 1);
	add_numeric(list, VAR_PHI, 1);
	add_numeric(list, VAR_EPI, 0);
	add_numeric(list, VAR_ZLP, 0);
	add_stop(list);
	add_numeric(list, VAR_WPM, 0);
	add_numeric(list, VAR_WPA, 0);
	add_numeric(list, VAR_ITX, 1);
	add_numeric(list, VAR_ITN, 1);
	add_text(list, VAR_TRIG);
	add_text(list, VAR_CYC);
	add_text(list, VAR_MASK);
	return list;
}

static void *lt_learnt_page(void *context)
{
	void *s = fw_malloc(0x2c);
	if (!s)
		return 0;
	void *list = fw_scrollbar_init(s, context, 7, STR_LT_TITLE, 0);
	add_learnt_header(list);
	add_accept(list);
	add_numeric(list, VAR_PHT, 1);
	add_numeric(list, VAR_PHI, 1);
	add_numeric(list, VAR_ZLR, 0);
	add_numeric(list, VAR_ZLV, 1);
	add_setvar_button(list, STR_CANCEL, 1, VAR_ZUI, 4);
	return list;
}

/* Ganchos em menu_controller_page_sync (0x0806E2E8), no lugar das duas leituras  bl variable_get  (pagina 0x1BC em
 * 0x0806E2F6, item 0x1BD em 0x0806E314). Igual ao 0204 (0x08047424): com o menu clinico aberto (ZUM != 0) e os alvos
 * validos esperando confirmacao (ZLS == 3) a pagina e a "Targets Learnt" com o cursor na linha 1 (Accept). */
static int lt_learnt_pending(void)
{
	return fw_variable_get(VAR_ZUM) != 0 && fw_variable_get(VAR_ZLS) == 3;
}

/* O gerenciador do 0401 pede o aviso "Calculating targets" ao comecar a calcular (0x080D4378: item 1 da ZPK) e nunca
 * desfaz o pedido; o do 0204 desfaz ao sair do calculo e ao sair do aprendizado (0x080BA118, 0x080BA57C). Sem isso o
 * dialogo "Calculating targets" volta depois do OK do resultado e fica na tela com o aparelho ja parado (medido).
 * Aqui: se o aviso esta na tela (SPM == 2) e o aprendizado nao esta calculando (ZLS != 2), desfaz o pedido. */
int lt_page_var_hook(int var_id)
{
	int page = fw_variable_get(var_id);
	if (fw_variable_get(VAR_SPM) == 2 && fw_variable_get(VAR_ZLS) != 2)
		fw_setvar_bit_clear(SET_ZPK, 1);
	return lt_learnt_pending() ? PAGE_LEARNT : page;
}

int lt_item_var_hook(int var_id)
{
	int item = fw_variable_get(var_id);
	return lt_learnt_pending() ? 1 : item;
}

void lt_create_pages(void *menu, void *context)
{
	fw_gui_create_menus(menu, context);

	void **inline_pages = (void **)((u8 *)menu + 0x3c);
	void **pages = (void **)fw_malloc((STOCK_PAGES + 2) * sizeof(*pages));
	if (!pages)
		return;
	fw_memcpy(pages, inline_pages, STOCK_PAGES * sizeof(*pages));
	pages[PAGE_LT] = lt_page(context);
	pages[PAGE_LEARNT] = lt_learnt_page(context);
	*(void ***)inline_pages = pages;
}

void lt_hook_mask(void *list, void *item)
{
	fw_add_item(list, item);          /* add original: Mask */

	void **action = (void **)fw_malloc(8);
	if (!action)
		return;
	action[0] = (void *)lt_start_vtable;
	action[1] = 0;
	void *s = fw_malloc(0x1c);
	if (!s)
		return;
	fw_add_item(list, fw_var_button(s, STR_LEARN_TARGETS, 0, VAR_ILE, action));
}

/* Gancho na acao de fabrica "ir para a pagina padrao" (0x08063C52): no lugar de  ldrb.w r1,[r0,#0x20].
 * Entrada r0 = controlador; saida r1 = pagina. So enquanto o aprendizado esta em curso
 * (comando ILE == 1 E contador ZIT != 0) a pagina padrao e a 15; fora disso, o valor de fabrica. */
__attribute__((naked)) void lt_default_page_hook(void)
{
	__asm__(
		"push {r3, r4, r5, lr}\n"
		"ldrb.w r4, [r0, #0x20]\n"
		"movw r0, #0x21A\n"
		"bl fw_variable_get\n"
		"cmp r0, #1\n"
		"bne 1f\n"
		"movw r0, #0x1F8\n"
		"bl fw_variable_get\n"
		"cbz r0, 1f\n"
		"movs r4, #15\n"
		"1:\n"
		"mov r1, r4\n"
		"pop {r3, r4, r5, pc}\n");
}
