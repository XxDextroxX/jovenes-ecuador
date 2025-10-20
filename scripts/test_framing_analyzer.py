"""
Script de prueba para el módulo framing_analyzer
Verifica que el módulo se pueda importar y usar correctamente
"""
import sys
import os

# Agregar directorio raíz al path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def test_import():
    """Test 1: Verificar que el módulo se puede importar"""
    print("Test 1: Importando módulo...")
    try:
        from modules.framing_analyzer import FramingAnalyzer
        print("✅ Módulo importado exitosamente")
        return True
    except Exception as e:
        print(f"❌ Error al importar módulo: {e}")
        return False

def test_model_initialization():
    """Test 2: Verificar que el modelo se puede inicializar"""
    print("\nTest 2: Inicializando modelo base...")
    try:
        from modules.framing_analyzer import FramingAnalyzer
        analyzer = FramingAnalyzer()
        print("✅ Modelo base inicializado exitosamente")
        print(f"   - Device: {analyzer.device}")
        print(f"   - Labels: {list(analyzer.label2id.keys())}")
        return True
    except Exception as e:
        print(f"❌ Error al inicializar modelo: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_prediction():
    """Test 3: Verificar que se puede hacer una predicción"""
    print("\nTest 3: Probando predicción...")
    try:
        from modules.framing_analyzer import FramingAnalyzer
        analyzer = FramingAnalyzer()

        # Texto de prueba con framing de victimización
        text = """
        Las familias afectadas por la violencia continúan sufriendo las consecuencias
        de la crisis. Muchos niños quedaron huérfanos y sin apoyo. El dolor de las
        víctimas es indescriptible y la injusticia prevalece.
        """

        result = analyzer.predict(text, title="Crisis afecta a familias")

        print("✅ Predicción realizada exitosamente")
        print(f"   - Frame: {result['frame']}")
        print(f"   - Confianza: {result['confidence']:.3f}")
        print(f"   - Probabilidades:")
        for label, prob in result['probabilities'].items():
            print(f"     - {label}: {prob:.3f}")

        return True
    except Exception as e:
        print(f"❌ Error en predicción: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_batch_prediction():
    """Test 4: Verificar predicción por batches"""
    print("\nTest 4: Probando predicción por batches...")
    try:
        from modules.framing_analyzer import FramingAnalyzer
        analyzer = FramingAnalyzer()

        texts = [
            "Las víctimas sufren las consecuencias de la violencia",
            "El gobierno debe rendir cuentas por sus acciones",
            "Hoy se reportaron tres casos nuevos en la ciudad"
        ]

        titles = [
            "Familias afectadas",
            "Exigen responsabilidad",
            "Reporte diario"
        ]

        results = analyzer.predict_batch(texts, titles)

        print("✅ Predicción por batches exitosa")
        for i, result in enumerate(results):
            print(f"   {i+1}. Frame: {result['frame']} (conf: {result['confidence']:.3f})")

        return True
    except Exception as e:
        print(f"❌ Error en predicción por batches: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_label_mapping():
    """Test 5: Verificar mapeo de etiquetas"""
    print("\nTest 5: Verificando mapeo de etiquetas...")
    try:
        from modules.framing_analyzer import FramingAnalyzer
        analyzer = FramingAnalyzer()

        expected_labels = ['victimization', 'responsibility', 'both', 'none']
        actual_labels = list(analyzer.label2id.keys())

        if sorted(expected_labels) == sorted(actual_labels):
            print("✅ Mapeo de etiquetas correcto")
            for label, id in analyzer.label2id.items():
                print(f"   - {label} → {id}")
            return True
        else:
            print(f"❌ Mapeo incorrecto. Esperado: {expected_labels}, Actual: {actual_labels}")
            return False
    except Exception as e:
        print(f"❌ Error verificando mapeo: {e}")
        return False

def main():
    """Ejecutar todos los tests"""
    print("=" * 60)
    print("PRUEBAS DEL MÓDULO FRAMING_ANALYZER")
    print("=" * 60)

    tests = [
        test_import,
        test_model_initialization,
        test_prediction,
        test_batch_prediction,
        test_label_mapping
    ]

    results = []
    for test in tests:
        results.append(test())

    print("\n" + "=" * 60)
    print("RESUMEN DE PRUEBAS")
    print("=" * 60)

    passed = sum(results)
    total = len(results)

    print(f"\nPruebas pasadas: {passed}/{total}")

    if passed == total:
        print("\n✅ ¡Todas las pruebas pasaron exitosamente!")
        print("\nEl módulo está listo para usar. Próximos pasos:")
        print("1. Ejecutar migración: python scripts/migrate_add_framing.py")
        print("2. Iniciar Streamlit y etiquetar artículos")
        print("3. Entrenar modelo personalizado")
        return 0
    else:
        print(f"\n❌ {total - passed} prueba(s) fallaron")
        print("\nRevisa los errores arriba y verifica:")
        print("- Dependencias instaladas (transformers, torch)")
        print("- Conexión a internet (para descargar modelo)")
        print("- Espacio en disco suficiente")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
