/* SPDX-License-Identifier: GPL-2.0 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "lkc.h"
static void txt(const char *a)
{
	if (!a) return;
	for (;*a;a++) putchar(*a=='\n'||*a=='\r'||*a=='\t'?' ':*a);
}
static void atom(void *data, struct symbol *s, const char *str)
{
	txt(str);
}
int main(int argc, char **argv)
{
	struct menu *m;
	if (argc!=4) return 1;
	conf_set_message_callback(NULL);
	conf_parse(argv[1]);
	if (conf_read(argv[2])) return 2;
	if (conf_write(argv[3])) return 3;
	menu_for_each_entry(m) {
		struct symbol *s=m->sym;
		const char *t;
		if (!s || !s->name || !s->name[0]) continue;
		sym_calc_value(s);
		printf("%s\t%s\t",s->name,sym_type_name(sym_get_type(s)));
		txt(sym_get_string_value(s));
		printf("\t%d\t%d\t",s->visible,sym_is_changeable(s));
		txt(m->filename);
		printf(":%d\t",m->lineno);
		txt(menu_get_prompt(m));
		putchar('\t');
		if (s->dir_dep.expr) expr_print(s->dir_dep.expr,atom,NULL,0);
		putchar('\t');
		if (s->rev_dep.expr) expr_print(s->rev_dep.expr,atom,NULL,0);
		for (struct menu *p=m->parent;p;p=p->parent) {
			t=menu_get_prompt(p);
			if (t && *t) {putchar('\t');txt(t);break;}
		}
		putchar('\n');
	}
	return 0;
}
