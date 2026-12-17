// SPDX-License-Identifier: GPL-2.0
// Link against the host kconfig objects from the same ACK tree as the .config.
#include <stdio.h>
#include "lkc.h"

static void field(const char *s)
{
    if (s)
        for (; *s; ++s)
            putchar(*s == '\t' || *s == '\r' || *s == '\n' ? ' ' : *s);
    putchar('\t');
}

int main(int argc, char **argv)
{
    struct menu *m;
    if (argc != 3) return 2;
    conf_parse(argv[1]);
    if (conf_read(argv[2])) return 1;
    menu_for_each_entry(m) {
        struct symbol *s = m->sym;
        if (!s || !s->name || s->type == S_UNKNOWN) continue;
        sym_calc_value(s);
        field(s->name);
        field(sym_type_name(s->type));
        field(sym_get_string_value(s));
        field(sym_is_changeable(s) ? "selectable" : "derived/hidden");
        field(menu_get_prompt(m));
        struct gstr dep = str_new();
        if (s->dir_dep.expr) expr_gstr_print(s->dir_dep.expr, &dep);
        field(str_get(&dep));
        str_free(&dep);
        printf("%s:%d\n",m->filename,m->lineno);
    }
    return ferror(stdout);
}
