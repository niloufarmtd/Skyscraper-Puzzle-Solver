from collections import deque
from typing import Callable, List, Tuple, Any
from CSP import CSP

class Solver(object):

    def __init__(self, csp: CSP, domain_heuristics: bool = False, variable_heuristics: bool = False, MAC: bool = False) -> None:
        """
        Initializes a Solver object.

        Args:
            csp (CSP): The Constraint Satisfaction Problem to be solved.
            domain_heuristics (bool, optional): Flag indicating whether to use domain heuristics (LCV). Defaults to False.
            variable_heuristics (bool, optional): Flag indicating whether to use variable heuristics (MRV). Defaults to False.
            MAC (bool, optional): Flag indicating whether to use the MAC algorithm. Defaults to False.
        """
        self.domain_heuristic = domain_heuristics
        self.variable_heuristic = variable_heuristics
        self.MAC = MAC
        self.csp = csp

        self.board_size = int(len(self.csp.variables) ** 0.5)

    def backtrack_solver(self) -> None | dict:
        """
        Backtracking algorithm to solve the constraint satisfaction problem (CSP).

        Returns:
            dict{any : any}: A dictionary of variable-value assignments that satisfy all constraints.
        """

        # base case for our recursive method
        if self.csp.is_complete() == True:
            print("We found the solution!!!!")
            print("Here's the solution assignment:")
            for key, value in self.csp.assignments.items():
                print(f"{key} = {value}")
            ans_dict = self.csp.assignments.copy()
            return ans_dict

        this_variable = self.select_unassigned_variable()
        domain_of_this_variable = self.ordered_domain_value(this_variable).copy()

        for value in domain_of_this_variable:
            print(f"Trying {this_variable} = {value}")

            removed_values_from_domain = list()
            self.csp.assign(this_variable, value)
            if self.csp.is_consistent(this_variable, value):
                ans_dict = self.backtrack_solver()
                if ans_dict != None:
                    return ans_dict
                removed_values_from_domain.append((this_variable, value))
                self.csp.un_assign(removed_values_from_domain, this_variable)
                print(f"Trying {this_variable} = {value} failed!!!")
            else:
                removed_values_from_domain.append((this_variable, value))
                self.csp.un_assign(removed_values_from_domain, this_variable)
                print(f"{this_variable} = {value} was inconsistent")

        return None


    def select_unassigned_variable(self) -> Any:
        """
        Selects an unassigned variable using the MRV heuristic or Random.

        Returns:
            any: The selected unassigned variable.
        """
        if self.variable_heuristic:
            return self.MRV(self.csp.unassigned_var)

        return self.csp.unassigned_var[0]

    def ordered_domain_value(self, variable: str) -> Any:
        """
        Returns a list of domain values for the given variable in a specific order.

        Args:
            variable (any): The name of the variable.

        Returns:
            List[any]: A list of domain values for the variable in a specific order.
        """
        if self.domain_heuristic:
            return self.LCV(variable)
        
        return self.csp.variables[variable]

    def apply_MAC(self) -> List[Any]:
        """
        Applies the Maintaining Arc Consistency (MAC) algorithm to the CSP.

        This function processes all constraints in the CSP to remove values
        from the domains of variables that are inconsistent with the constraints.

        Returns:
            List[Any]: A list of values that were removed from the domains of variables.
        """
        constraint_arcs = deque(self.csp.constraints)
        
        removed = []
        while constraint_arcs:
            constraint, variables = constraint_arcs.popleft()

            # Binary constraint
            if len(variables) == 2:
                x, y = variables
                removed_values = self.binary_arc_reduce(x, y, constraint)
                if removed_values:
                    removed.extend(removed_values)

                    for con, vars_in_con in self.csp.var_constraints[x]:
                        if con != constraint:
                            constraint_arcs.append([con, [x, y]])
            else: # n-ary constraint (n>2)
                removed_values = self.multi_arc_reduce(variables, constraint)
                if removed_values:
                    removed.extend(removed_values)
  
                    for var in variables:
                        for con, vars_in_con in self.csp.var_constraints[var]:
                            if con != constraint:
                                constraint_arcs.append([con, vars_in_con])
        return removed
    
    def all_combinations(self, variables: List[str], value_x: Any) -> List[tuple]:
        domain_combinations = list()
        domains = [self.csp.variables[var] for var in variables]  # List of domains for each variable
        
        # generate all combinations recursively using "generate_combinations()"
        def generate_combinations(index: int, current_combination: list):
            # base case
            if index == len(domains):
                domain_combinations.append((value_x, *current_combination))
                return
            
            # branching
            for value in domains[index]:
                generate_combinations(index + 1, current_combination + [value])
        
        generate_combinations(0, [])
        
        return domain_combinations

    
    def multi_arc_reduce(self, variables: List[Any], constraint_func: Callable) -> List[Tuple[Any, Any]]:
        """
        Reduces the domains of variables based on the specified constraint.

        Args:
            constraint_func (Callable): The constraint function that defines the
                                         relationship between the variables.
            variables (List[Any]): A list of variable names whose domains are
                                   to be reduced.

        Returns:
            List[Tuple[Any, Any]]: A list of tuples where each tuple contains
                                    a variable name and a value that was removed
                                    from the variable's domain.
        """

        removed_values = list()
        for left_side_variable in variables:
            right_side_variables = [v for v in variables if v != left_side_variable]

            for value in self.csp.variables[left_side_variable][:]:
                satisfied = False
                for left_right_side_combination in self.all_combinations(right_side_variables, value):
                    if constraint_func(*left_right_side_combination) == True:
                        satisfied = True
                        break

                if not satisfied:
                    self.csp.variables[left_side_variable].remove(value)
                    removed_values.append((left_side_variable, value))

            if removed_values:
                return removed_values

            return None

    def binary_arc_reduce(self, x: Any, y: Any, constraint_func: Callable) -> list[Any] | None:
        """
        Reduce the domain of variable x based on the constraints between x and y.

        Args:
            x (Any): The first variable whose domain is being reduced.
            y (Any): The second variable used to check constraints against x.
            constraint_func (callable): A function that checks the consistency
                                        between two values.

        Returns:
            list[Any] | None: A list of deleted values from the domain of variable x
                              if any values were removed, None otherwise.
        """
        removed_values = []
        for x_val in self.csp.variables[x][:]:
            satisfy = False
            for y_val in self.csp.variables[y]:
                if constraint_func(x_val, y_val):
                    satisfy = True
                    break
            if not satisfy:
                self.csp.variables[x].remove(x_val)
                removed_values.append((x, x_val))
        return removed_values if removed_values else None
    
    def MRV(self, variables) -> Any:
        """
        Selects the variable with the Minimum Remaining Values (MRV) heuristic.

        Args:
            variables (List[Any]): A list of unassigned variables.

        Returns:
            Any: The variable with the fewest remaining values.
        """
        mrv_variable = variables[0]
        mrv_variable_domain_length = len(self.csp.variables[mrv_variable])
        for variable in variables:
            if len(self.csp.variables[variable]) < mrv_variable_domain_length:
                mrv_variable = variable
                mrv_variable_domain_length = len(self.csp.variables[variable])

        return mrv_variable

    def LCV(self, variable: Any) -> List[Any]:
        """
        Orders the values of a variable based on the Least Constraining Value (LCV) heuristic.

        Args:
            variable (Any): The variable for which to order the values.

        Returns:
            List[Any]: A list of values sorted based on the number of constraints they impose.
        """
        def count_constraints(value):
            constraining_effect = 0

            for _, vars_in_constraint in self.csp.var_constraints.get(variable, []):
                for var in vars_in_constraint:
                        if var != variable:
                            # if "value" is in the domain of another variable, it restricts it
                            if value in self.csp.variables[var]:
                                constraining_effect += 1
            
            return constraining_effect

        # Sort values of the variable
        return sorted(self.csp.variables[variable], key=lambda val: count_constraints(val))
