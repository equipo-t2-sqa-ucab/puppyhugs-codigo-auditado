package com.puppyhugs.dto;

import com.puppyhugs.model.Producto.CategoriaProducto;
import com.puppyhugs.model.Producto.EstadoProducto;
import jakarta.validation.Validation;
import jakarta.validation.Validator;
import jakarta.validation.ValidatorFactory;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Pruebas UNITARIAS de Bean Validation: sin levantar Spring Boot ni persistencia. */
class ProductoRequestDTOSqaTest {

    private ProductoRequestDTO dtoValido() {
        ProductoRequestDTO dto = new ProductoRequestDTO();
        dto.setNombre("Accesorio de prueba");
        dto.setCodigoInterno("SQA-DTO-001");
        dto.setCategoria(CategoriaProducto.ACCESORIO);
        dto.setCantidadDisponible(3);
        dto.setPrecio(new BigDecimal("11.50"));
        dto.setEstado(EstadoProducto.ACTIVO);
        return dto;
    }

    @Test
    void dtoValidoNoTieneInfracciones() {
        try (ValidatorFactory factory = Validation.buildDefaultValidatorFactory()) {
            Validator validator = factory.getValidator();
            assertTrue(validator.validate(dtoValido()).isEmpty());
        }
    }

    @Test
    void rechazaPrecioNegativoYCantidadCero() {
        try (ValidatorFactory factory = Validation.buildDefaultValidatorFactory()) {
            ProductoRequestDTO dto = dtoValido();
            dto.setPrecio(new BigDecimal("-1"));
            dto.setCantidadDisponible(0);
            Validator validator = factory.getValidator();
            assertFalse(validator.validate(dto).isEmpty());
            assertTrue(validator.validate(dto).stream().anyMatch(v -> "precio".equals(v.getPropertyPath().toString())));
            assertTrue(validator.validate(dto).stream().anyMatch(v -> "cantidadDisponible".equals(v.getPropertyPath().toString())));
        }
    }
}
