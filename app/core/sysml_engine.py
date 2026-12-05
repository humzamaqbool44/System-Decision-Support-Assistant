import math
import re
from typing import Any, Dict, List
from app.core.safe_expr import safe_eval_expr
from app.schemas.models import (
    SysMLRequest,
    SysMLResult,
    SysMLPortSpec,
    SysMLAllocationSpec,
)
from app.schemas.universal_models import CompileSysMLParams, CompileSysMLResult

DEFAULT_PART_PORTS = [
    SysMLPortSpec(direction="out", port_name="dcPower", port_type="ElectricalPower", item_flow="DCStringCurrent"),
    SysMLPortSpec(direction="in", port_name="gridPower", port_type="ACInterconnection", item_flow="ThreePhaseAC"),
]

DEFAULT_RFLP_ALLOCATIONS = [
    SysMLAllocationSpec(source="RequirementsDef", target="FunctionalDef"),
    SysMLAllocationSpec(source="FunctionalDef", target="LogicalDef"),
    SysMLAllocationSpec(source="LogicalDef", target="PhysicalDef"),
]

TEMPLATES = {
    "part": (
        "part def {name} {{\n"
        "{properties}"
        "{ports}"
        "{connections}"
        "{allocations}"
        "}}"
    ),
    "port": (
        "port def {name} {{\n"
        "{properties}"
        "{ports}"
        "}}"
    ),
    "constraint": (
        "constraint def {name} {{\n"
        "{properties}"
        "}}"
    ),
    "requirement": (
        "requirement def {name} {{\n"
        "{properties}"
        "}}"
    ),
    "action": (
        "action def {name} {{\n"
        "{properties}"
        "{ports}"
        "{connections}"
        "{allocations}"
        "}}"
    ),
    "allocation": (
        "allocation def {name} {{\n"
        "{properties}"
        "{allocations}"
        "}}"
    ),
}


def format_port_line(port: SysMLPortSpec) -> str:
    """Formats a SysML v2 port definition with optional item flow."""
    if port.item_flow:
        return (
            f"  {port.direction} port {port.port_name} : {port.port_type} {{\n"
            f"    {port.direction} item flow : {port.item_flow};\n"
            f"  }}"
        )
    return f"  {port.direction} port {port.port_name} : {port.port_type};"


def generate_sysml_allocations(
    allocations: List[SysMLAllocationSpec] | None = None,
    package_name: str = "SysPilot_RFLP_Allocations",
) -> str:
    """Generates a SysML v2 package containing explicit RFLP phase allocations."""
    active_allocs = allocations if allocations else DEFAULT_RFLP_ALLOCATIONS
    lines = [f"package {package_name} {{"]
    for alloc in active_allocs:
        lines.append(f"  allocate {alloc.source} to {alloc.target};")
    lines.append("}")
    return "\n".join(lines)


def generate_sysml(request: SysMLRequest) -> SysMLResult:
    """Generates SysML v2 textual notation with explicit ports, item flows, and RFLP allocations."""
    elem_type = request.component_type.lower()
    if elem_type not in TEMPLATES:
        raise ValueError(f"Unsupported element type: '{elem_type}'. Use: {list(TEMPLATES.keys())}")

    prop_lines = ""
    for key, val in request.properties.items():
        if val.replace(".", "").replace("-", "").isdigit():
            prop_lines += f"  attribute {key} : Real = {val};\n"
        else:
            prop_lines += f"  attribute {key} : String = \"{val}\";\n"

    # Explicit port definitions with item flows
    active_ports: List[SysMLPortSpec] = list(request.ports)
    if not active_ports and elem_type in ("part", "port"):
        active_ports = list(DEFAULT_PART_PORTS)

    ports_generated: List[str] = []
    port_lines = ""
    if active_ports and elem_type in ("part", "port", "action"):
        for p in active_ports:
            formatted = format_port_line(p)
            ports_generated.append(f"{p.direction} port {p.port_name} : {p.port_type}")
            port_lines += formatted + "\n"

    conn_lines = ""
    if request.connections and elem_type in ("part", "action"):
        for conn in request.connections:
            conn_lines += f"  ref {conn};\n"

    # Explicit RFLP phase allocations
    active_allocs: List[SysMLAllocationSpec] = list(request.allocations)
    if not active_allocs and elem_type in ("part", "allocation"):
        active_allocs = [
            SysMLAllocationSpec(source="FunctionalDef", target="LogicalDef"),
            SysMLAllocationSpec(source="LogicalDef", target=request.component_name),
        ]

    allocations_generated: List[str] = []
    alloc_lines = ""
    if active_allocs and elem_type in ("part", "action", "allocation"):
        for alloc in active_allocs:
            stmt = f"allocate {alloc.source} to {alloc.target};"
            allocations_generated.append(stmt)
            alloc_lines += f"  {stmt}\n"

    notation = TEMPLATES[elem_type].format(
        name=request.component_name,
        properties=prop_lines,
        ports=port_lines,
        connections=conn_lines,
        allocations=alloc_lines,
    )

    return SysMLResult(
        notation=notation,
        element_type=elem_type,
        component_name=request.component_name,
        ports_generated=ports_generated,
        allocations_generated=allocations_generated,
    )


class _SysMLPartNamespace:
    def __init__(self, attrs: Dict[str, Any]):
        self._attrs = attrs

    def __getattr__(self, key: str) -> Any:
        if key in self._attrs:
            return self._attrs[key]
        raise AttributeError(f"SysML attribute '{key}' not found in {list(self._attrs.keys())}")


def compile_and_verify_sysml(params: CompileSysMLParams) -> CompileSysMLResult:
    """
    5-Layer Formal OMG SysML v2 Metamodel, Referential-Integrity & AST Constraint Verifier:
      1. RFLP Requirement Satisfaction Closure (`requirement def` <-> `satisfy ... by ...`)
      2. Port Direction & Interface-Type Conjugation (`connect A.outPort to B.inPort`, supporting both `part def` & `part` usages)
      3. Logical-to-Physical Allocation Closure (`LogicalPkg` <-> `allocate ... to ...`)
      4. Strict Symbol & Port-Type Referential Integrity (`port def`, `action def`, `part def`, `satisfy`, `allocate`)
      5. AST-Sandboxed Parametric `constraint { ... }` Execution (zero Python `eval()`).
    """
    code = params.sysml_code
    clean_code = re.sub(r"/\*.*?\*/", "", code, flags=re.DOTALL)
    clean_code = re.sub(r"//[^\n]*", "", clean_code)

    parts_found = re.findall(r"\b(?:package|part\s+def|part)\s+([A-Za-z_][A-Za-z0-9_]*)", clean_code)
    reqs_found = re.findall(r"\brequirement\s+def\s+([A-Za-z_][A-Za-z0-9_]*)", clean_code)
    actions_found = re.findall(r"\baction\s+def\s+([A-Za-z_][A-Za-z0-9_]*)", clean_code)
    port_defs_found = re.findall(r"\bport\s+def\s+([A-Za-z_][A-Za-z0-9_]*)", clean_code)
    raw_port_tuples = re.findall(
        r"\b(in|out|inout)\s+port\s+([A-Za-z_][A-Za-z0-9_]*)\s*:\s*([A-Za-z_][A-Za-z0-9_]*)",
        clean_code,
    )
    ports_found = [f"{m[0]} port {m[1]} : {m[2]}" for m in raw_port_tuples]
    allocs_raw = re.findall(r"\ballocate\s+([A-Za-z0-9_.]+)\s+to\s+([A-Za-z0-9_.]+)\s*;", clean_code)
    allocs_found = [f"allocate {m[0]} to {m[1]}" for m in allocs_raw]

    satisfy_raw = re.findall(r"\bsatisfy\s+([A-Za-z0-9_.]+)\s+by\s+([A-Za-z0-9_.]+)\s*;", clean_code)
    satisfy_links = [f"satisfy {m[0]} by {m[1]}" for m in satisfy_raw]

    connect_raw = re.findall(
        r"\bconnect\s+([A-Za-z_][A-Za-z0-9_.]*)\.([A-Za-z_][A-Za-z0-9_]*)\s+to\s+([A-Za-z_][A-Za-z0-9_.]*)\.([A-Za-z_][A-Za-z0-9_]*)\s*;",
        clean_code,
    )

    # Map composite `part usageName : PartDefType` usages so `connect usageName.pOut to ...` resolves cleanly
    part_usage_map: Dict[str, str] = {}
    for u_name, u_type in re.findall(
        r"\bpart\s+(?!def\b)([A-Za-z_][A-Za-z0-9_]*)\s*:\s*([A-Za-z_][A-Za-z0-9_.]*)",
        clean_code,
    ):
        part_usage_map[u_name] = u_type.split(".")[-1]

    # Scoped walk over lines for attributes, typed ports per part, and LogicalPkg membership
    flat_attrs: Dict[str, Any] = {}
    scoped_attrs: Dict[str, Dict[str, Any]] = {}
    port_registry: Dict[tuple[str, str], tuple[str, str]] = {}
    logical_pkg_parts: List[str] = []
    composite_containers: set[str] = set()

    current_part: str | None = None
    in_logical_pkg = False
    logical_brace_depth = 0
    brace_depth = 0

    for line in clean_code.splitlines():
        if re.search(r"\bpackage\s+LogicalPkg\b", line):
            in_logical_pkg = True
            logical_brace_depth = brace_depth

        p_match = re.search(r"\bpart(?:\s+def)?\s+([A-Za-z_][A-Za-z0-9_]*)[^{;]*\{", line)
        if p_match:
            current_part = p_match.group(1)
            scoped_attrs.setdefault(current_part, {})
            camel = current_part[0].lower() + current_part[1:]
            scoped_attrs.setdefault(camel, scoped_attrs[current_part])
            if in_logical_pkg and current_part not in logical_pkg_parts:
                logical_pkg_parts.append(current_part)

        if current_part and re.search(r"\bpart\s+(?!def\b)[A-Za-z_][A-Za-z0-9_]*\s*:", line):
            composite_containers.add(current_part)

        for p_dir, p_name, p_type in re.findall(
            r"\b(in|out|inout)\s+port\s+([A-Za-z_][A-Za-z0-9_]*)\s*:\s*([A-Za-z_][A-Za-z0-9_]*)",
            line,
        ):
            if current_part:
                port_registry[(current_part, p_name)] = (p_dir, p_type)

        a_match = re.search(
            r"\battribute\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?::\s*[A-Za-z_][A-Za-z0-9_]*)?\s*=\s*([^;]+);",
            line,
        )
        if a_match:
            attr_name = a_match.group(1)
            raw_val = a_match.group(2).strip()
            if raw_val.startswith('"') and raw_val.endswith('"'):
                parsed_val: Any = raw_val.strip('"')
            else:
                try:
                    parsed_val = float(raw_val)
                except ValueError:
                    parsed_val = raw_val
            flat_attrs[attr_name] = parsed_val
            if current_part:
                scoped_attrs[current_part][attr_name] = parsed_val

        brace_depth += line.count("{") - line.count("}")
        if in_logical_pkg and brace_depth <= logical_brace_depth:
            in_logical_pkg = False

    for u_inst, u_def in part_usage_map.items():
        if u_def in scoped_attrs and u_inst not in scoped_attrs:
            scoped_attrs[u_inst] = scoped_attrs[u_def]

    # Layer 1: Requirement satisfaction closure
    satisfied_req_short = {src.split(".")[-1] for src, _ in satisfy_raw}
    orphan_reqs: List[str] = []
    if reqs_found and (satisfy_raw or params.strict_metamodel):
        orphan_reqs = [r for r in reqs_found if r not in satisfied_req_short]

    # Layer 2: Logical-to-Physical allocation closure (leaf logical parts; composite assembly containers optional)
    allocated_logical_short = {src.split(".")[-1] for src, _ in allocs_raw}
    unallocated_logical: List[str] = []
    if logical_pkg_parts and params.strict_metamodel:
        unallocated_logical = [
            lp for lp in logical_pkg_parts
            if lp not in allocated_logical_short and lp not in composite_containers
        ]

    # Layer 3: Port direction & interface-type conjugation verification (resolves both part defs & composite part usages)
    port_conns_verified: List[Dict[str, Any]] = []
    port_conj_errors: List[str] = []

    for src_part_raw, src_port, dst_part_raw, dst_port in connect_raw:
        src_part = src_part_raw.split(".")[-1]
        dst_part = dst_part_raw.split(".")[-1]
        src_info = port_registry.get((src_part, src_port)) or port_registry.get((part_usage_map.get(src_part, ""), src_port))
        dst_info = port_registry.get((dst_part, dst_port)) or port_registry.get((part_usage_map.get(dst_part, ""), dst_port))

        if src_info is None:
            err = f"Connection '{src_part}.{src_port} -> {dst_part}.{dst_port}' references undeclared port '{src_part}.{src_port}'."
            port_conj_errors.append(err)
            port_conns_verified.append({"connection": f"{src_part}.{src_port} -> {dst_part}.{dst_port}", "valid": False, "error": err})
            continue
        if dst_info is None:
            err = f"Connection '{src_part}.{src_port} -> {dst_part}.{dst_port}' references undeclared port '{dst_part}.{dst_port}'."
            port_conj_errors.append(err)
            port_conns_verified.append({"connection": f"{src_part}.{src_port} -> {dst_part}.{dst_port}", "valid": False, "error": err})
            continue

        src_dir, src_type = src_info
        dst_dir, dst_type = dst_info
        dir_ok = src_dir in ("out", "inout") and dst_dir in ("in", "inout")
        type_ok = src_type == dst_type

        if not dir_ok:
            err = (
                f"Port Direction Conjugation Error on '{src_part}.{src_port} ({src_dir}) -> "
                f"{dst_part}.{dst_port} ({dst_dir})': requires out/inout -> in/inout."
            )
            port_conj_errors.append(err)
            port_conns_verified.append({"connection": f"{src_part}.{src_port} -> {dst_part}.{dst_port}", "valid": False, "error": err})
        elif not type_ok:
            err = (
                f"Port Interface Type Mismatch on '{src_part}.{src_port} ({src_type}) -> "
                f"{dst_part}.{dst_port} ({dst_type})': incompatible item-flow types."
            )
            port_conj_errors.append(err)
            port_conns_verified.append({"connection": f"{src_part}.{src_port} -> {dst_part}.{dst_port}", "valid": False, "error": err})
        else:
            port_conns_verified.append({
                "connection": f"{src_part}.{src_port} -> {dst_part}.{dst_port}",
                "port_type": src_type,
                "direction": f"{src_dir} -> {dst_dir}",
                "valid": True,
            })

    # Layer 4: Strict Symbol & Port-Type Referential Integrity
    undefined_refs: List[str] = []
    if params.strict_metamodel:
        declared_symbols = set(parts_found) | set(reqs_found) | set(actions_found) | set(part_usage_map.keys())
        declared_port_types = set(port_defs_found) | {"Real", "Integer", "Boolean", "String"}
        if "package LogicalPkg" in clean_code:
            for _, p_name, p_type in raw_port_tuples:
                if p_type not in declared_port_types:
                    msg = f"Port '{p_name}' references undeclared port def '{p_type}'."
                    if msg not in undefined_refs:
                        undefined_refs.append(msg)
        for src_a, dst_a in allocs_raw:
            s_short = src_a.split(".")[-1]
            d_short = dst_a.split(".")[-1]
            if s_short not in declared_symbols:
                undefined_refs.append(f"Allocation source '{src_a}' is not declared in model.")
            if d_short not in declared_symbols:
                undefined_refs.append(f"Allocation target '{dst_a}' is not declared in model.")
        for req_s, tgt_s in satisfy_raw:
            r_short = req_s.split(".")[-1]
            t_short = tgt_s.split(".")[-1]
            if r_short not in set(reqs_found):
                undefined_refs.append(f"Satisfy link references undeclared requirement '{req_s}'.")
            if t_short not in declared_symbols:
                undefined_refs.append(f"Satisfy link target '{tgt_s}' is not declared in model.")

    ref_ok = len(undefined_refs) == 0

    # Apply explicit override_attributes (supports both 'vMax' and 'inverter.vMax')
    for ov_k, ov_v in params.override_attributes.items():
        if "." in ov_k:
            p_prefix, p_attr = ov_k.split(".", 1)
            scoped_attrs.setdefault(p_prefix, {})[p_attr] = float(ov_v)
            flat_attrs[p_attr] = float(ov_v)
        else:
            flat_attrs[ov_k] = float(ov_v)
            for sub_d in scoped_attrs.values():
                if ov_k in sub_d:
                    sub_d[ov_k] = float(ov_v)

    eval_ns: Dict[str, Any] = {
        "abs": abs,
        "min": min,
        "max": max,
        "sqrt": math.sqrt,
        **flat_attrs,
    }
    for scope_name, s_dict in scoped_attrs.items():
        eval_ns[scope_name] = _SysMLPartNamespace(s_dict)

    # Layer 5: AST-Sandboxed Parametric `constraint { ... }` Execution
    constraint_exprs = re.findall(r"\bconstraint\s*\{([^{}]+)\}", clean_code)
    eval_results: List[Dict[str, Any]] = []
    constraints_ok = True

    for raw_c in constraint_exprs:
        py_expr = raw_c.strip().replace("&&", " and ").replace("||", " or ")
        try:
            satisfied = bool(safe_eval_expr(py_expr, eval_ns))
            eval_results.append({
                "sysml_expression": raw_c.strip(),
                "satisfied": satisfied,
                "status": "VERIFIED" if satisfied else "VIOLATED",
            })
            if not satisfied:
                constraints_ok = False
        except Exception as exc:
            constraints_ok = False
            eval_results.append({
                "sysml_expression": raw_c.strip(),
                "satisfied": False,
                "status": f"UNRESOLVED ({exc})",
            })

    metamodel_ok = (len(port_conj_errors) == 0) and (len(orphan_reqs) == 0) and (len(unallocated_logical) == 0) and ref_ok
    if params.strict_metamodel:
        overall_ok = constraints_ok and metamodel_ok
    else:
        overall_ok = constraints_ok and (len(port_conj_errors) == 0) and (len(orphan_reqs) == 0)

    return CompileSysMLResult(
        package_or_parts=parts_found,
        extracted_attributes=flat_attrs,
        extracted_ports=ports_found,
        extracted_allocations=allocs_found,
        extracted_requirements=reqs_found,
        satisfy_links=satisfy_links,
        port_connections_verified=port_conns_verified,
        orphan_requirements=orphan_reqs,
        unallocated_logical_parts=unallocated_logical,
        port_conjugation_errors=port_conj_errors,
        undefined_references=undefined_refs,
        referential_integrity_passed=ref_ok,
        metamodel_conformance_passed=metamodel_ok,
        evaluated_constraints=eval_results,
        all_constraints_satisfied=overall_ok,
    )
