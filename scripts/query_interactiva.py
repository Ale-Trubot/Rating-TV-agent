#!/usr/bin/env python3
"""
Interfaz interactiva para consultas de rating
"""
import sys
from rating_agent_simple import RatingAgentSimple

def main():
    print("🤖 Rating TV Agent - Interfaz Interactiva")
    print("=" * 80)
    print()
    print("Ejemplos de preguntas:")
    print("  • ¿Cuál fue el mejor canal el 23 de febrero?")
    print("  • ¿Cómo le fue a TVN vs Mega el lunes?")
    print("  • ¿Qué día tuvo Mega su mejor rating?")
    print()
    print("Escribe 'salir' para terminar.")
    print("=" * 80)
    print()
    
    agent = RatingAgentSimple()
    
    try:
        while True:
            # Leer pregunta
            pregunta = input("\n🔍 Pregunta: ").strip()
            
            if not pregunta:
                continue
            
            if pregunta.lower() in ['salir', 'exit', 'quit', 'q']:
                print("\n👋 ¡Hasta luego!")
                break
            
            # Procesar consulta
            print()
            resultado = agent.query(pregunta, verbose=False)
            
            if resultado.get('error'):
                print(f"❌ Error: {resultado['mensaje']}")
                print(f"\n📝 SQL generado:\n{resultado['sql']}")
            else:
                print("📊 Respuesta:")
                print("─" * 80)
                print(resultado['respuesta'])
                
                # Opción de ver datos
                if len(resultado['datos']) > 0:
                    ver_datos = input("\n¿Quieres ver los datos completos? (s/n): ").strip().lower()
                    if ver_datos == 's':
                        print("\n📋 Datos:")
                        print(resultado['datos'].to_string())
                
                # Opción de ver SQL
                ver_sql = input("\n¿Quieres ver la query SQL? (s/n): ").strip().lower()
                if ver_sql == 's':
                    print(f"\n📝 SQL:\n{resultado['sql']}")
    
    except KeyboardInterrupt:
        print("\n\n👋 Interrumpido por el usuario. ¡Hasta luego!")
    
    finally:
        agent.close()


if __name__ == "__main__":
    main()
