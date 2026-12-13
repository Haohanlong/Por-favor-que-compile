"""Bosque aleatorio de regresión para entradas discretas de la demo.

Al entrenar cada árbol se muestrean filas con reemplazo. Cada nodo elige
un subconjunto de variables al azar y minimiza el error cuadrático entre sus cortes.
Cada hoja conserva la distribución de respuestas de 0 a 10.
"""
import numpy as np
from escala import LEVELS, MAX

N = len(LEVELS)


class Bosque:
    def __init__(self, min_hoja=80, arboles=40, profundidad=9, semilla=712):
        self.min_hoja = min_hoja
        self.n = arboles
        self.profundidad = profundidad
        self.semilla = semilla

    def fit(self, X, y):
        X = np.asarray(X)
        y = np.asarray(y)
        if X.ndim != 2 or X.shape[0] != len(y) or X.shape[1] < 1 or y.ndim != 1 or len(y) == 0:
            raise ValueError("Se necesitan entradas válidas y una columna de resultados.")
        if not (np.isin(X, LEVELS).all() and np.isin(y, LEVELS).all()):
            raise ValueError("Todas las respuestas deben ser enteros de 0 a 10.")
        rng = np.random.default_rng(self.semilla)
        self.num_features = X.shape[1]
        # Agrupar las combinaciones repetidas reduce el trabajo en los nodos.
        distintos, indices = np.unique(X.astype(int), axis=0, return_inverse=True)
        codigo = indices.reshape(-1) * N + y.astype(int)
        self.trees = []
        for _ in range(self.n):
            muestra = rng.choice(codigo, size=len(y), replace=True)
            cuentas = np.bincount(muestra, minlength=len(distintos)*N).reshape(-1, N)
            self.trees.append(self._nodo(distintos, cuentas, 0, rng))
        return self

    def _nodo(self, X, cuentas, nivel, rng):
        total = cuentas.sum(axis=0)
        n = int(total.sum())
        if nivel >= self.profundidad or n < 2*self.min_hoja or np.count_nonzero(total) == 1:
            return total.tolist()
        pesos = cuentas.sum(axis=1)
        sumas = cuentas @ np.arange(N)
        sy = sumas.sum()
        mejor = 1e-10
        corte = None
        for j in rng.choice(self.num_features, size=min(self.num_features, 7), replace=False):
            cantidad = np.bincount(X[:, j], weights=pesos, minlength=N).cumsum()
            valor = np.bincount(X[:, j], weights=sumas, minlength=N).cumsum()
            for k in range(MAX):
                izquierda = cantidad[k]
                derecha = n - izquierda
                if min(izquierda, derecha) < self.min_hoja:
                    continue
                ganancia = valor[k]**2/izquierda + (sy-valor[k])**2/derecha - sy**2/n
                if ganancia > mejor:
                    mejor = ganancia
                    corte = int(j), k
        if corte is None:
            return total.tolist()
        j, k = corte
        izq = X[:, j] <= k
        return [j, k, self._nodo(X[izq], cuentas[izq], nivel+1, rng),
                self._nodo(X[~izq], cuentas[~izq], nivel+1, rng)]

    def distribucion(self, X):
        X = np.asarray(X)
        if X.ndim != 2 or X.shape[1] != self.num_features or not np.isin(X, LEVELS).all():
            raise ValueError("Cada fila necesita valores enteros de 0 a 10.")
        salida = np.zeros((len(X), N))

        def recorrer(nodo, filas):
            if len(filas) == 0:
                return
            if len(nodo) == N:
                salida[filas] += np.asarray(nodo) / sum(nodo)
                return
            j, k, izquierdo, derecho = nodo
            mascara = X[filas, j] <= k
            recorrer(izquierdo, filas[mascara])
            recorrer(derecho, filas[~mascara])

        for arbol in self.trees:
            recorrer(arbol, np.arange(len(X)))
        return salida / len(self.trees)

    def predict(self, X):
        return self.distribucion(X) @ np.arange(N)
