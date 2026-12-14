"""Detectores semisupervisados: se ajustan solo con observaciones normales y entregan una
puntuación de anomalía (mayor = más anómalo). El umbral es el percentil 99,5 de las puntuaciones
de entrenamiento, igual que en el modelo exportado al firmware."""
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.svm import OneClassSVM

PERCENTIL = 99.5
SEMILLA = 42


class Detector:
    nombre = "base"

    def ajustar(self, X):
        raise NotImplementedError

    def puntuar(self, X):
        raise NotImplementedError

    def fijar_umbral(self, X):
        self.umbral = float(np.percentile(self.puntuar(X), PERCENTIL))
        return self

    def anomalia(self, X):
        return self.puntuar(X) > self.umbral


class Mahalanobis(Detector):
    nombre = "Mahalanobis"

    def ajustar(self, X):
        self.scaler = StandardScaler().fit(X)
        Z = self.scaler.transform(X)
        self.mu = Z.mean(axis=0)
        self.inv_cov = np.linalg.pinv(np.cov(Z.T))
        return self.fijar_umbral(X)

    def puntuar(self, X):
        D = self.scaler.transform(X) - self.mu
        return np.sqrt(np.sum(D @ self.inv_cov * D, axis=1))

    def n_parametros(self):
        p = len(self.mu)
        return 2 * p + p + p * p + 1   # medias y desviaciones, mu, matriz inversa y umbral


class UmbralEstatico(Detector):
    """Anomalía cuando el nivel suavizado del gas (columna 0) cae bajo el percentil 0,5 de los datos normales."""
    nombre = "Umbral estático"

    def ajustar(self, X):
        return self.fijar_umbral(X)

    def puntuar(self, X):
        return -np.asarray(X)[:, 0]

    def n_parametros(self):
        return 1


class BosqueAislamiento(Detector):
    nombre = "Isolation Forest"

    def ajustar(self, X):
        self.scaler = StandardScaler().fit(X)
        self.m = IsolationForest(n_estimators=100, max_samples=256, random_state=SEMILLA, n_jobs=-1)
        self.m.fit(self.scaler.transform(X))
        return self.fijar_umbral(X)

    def puntuar(self, X):
        return -self.m.score_samples(self.scaler.transform(X))

    def n_nodos(self):
        return int(sum(e.tree_.node_count for e in self.m.estimators_))


class SVMUnaClase(Detector):
    nombre = "One-Class SVM"
    N_ENTRENAMIENTO = 10000   # submuestra aleatoria: el costo de entrenamiento crece con el cuadrado de n

    def ajustar(self, X):
        rng = np.random.default_rng(SEMILLA)
        idx = rng.choice(len(X), size=min(self.N_ENTRENAMIENTO, len(X)), replace=False)
        self.scaler = StandardScaler().fit(X)
        self.m = OneClassSVM(kernel="rbf", gamma="scale", nu=0.01)
        self.m.fit(self.scaler.transform(np.asarray(X)[idx]))
        return self.fijar_umbral(X)

    def puntuar(self, X):
        return -self.m.decision_function(self.scaler.transform(X))

    def n_vectores(self):
        return int(self.m.support_vectors_.shape[0])


class Autocodificador(Detector):
    """Red 5-3-5 (ReLU en la capa intermedia, salida lineal), como en el notebook original."""
    nombre = "Autocodificador"

    def ajustar(self, X):
        self.scaler = StandardScaler().fit(X)
        Z = self.scaler.transform(X)
        self.m = MLPRegressor(hidden_layer_sizes=(3,), activation="relu", max_iter=60,
                              batch_size=64, random_state=SEMILLA)
        self.m.fit(Z, Z)
        return self.fijar_umbral(X)

    def puntuar(self, X):
        Z = self.scaler.transform(X)
        return np.mean((Z - self.m.predict(Z)) ** 2, axis=1)

    def n_parametros(self):
        return int(sum(w.size for w in self.m.coefs_) + sum(b.size for b in self.m.intercepts_))


DETECTORES = [UmbralEstatico, Mahalanobis, BosqueAislamiento, SVMUnaClase, Autocodificador]
