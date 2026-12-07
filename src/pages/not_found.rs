use crate::components::language_context::use_language;
use crate::components::window::WindowProps;
use crate::types::Language;

use rand::prelude::*;
use yew::prelude::*;

#[derive(Properties, PartialEq)]
pub struct PageNotFoundLoaderProps {
    pub path: String,
}

#[function_component(PageNotFoundLoader)]
pub fn page_not_found_loader(props: &PageNotFoundLoaderProps) -> Html {
    let mut path = props.path.clone();
    path.remove(0); // remove '/' from the path
    let language = use_language().language;

    let mut rng = rand::thread_rng();

    let (title, message) = match language {
        Language::English => {
            let animals = vec![
                "monkey", "platypus", "phoenix", "koala", "horse", "cat", "dog", "panda",
                "axolotl", "dolphin",
            ];
            let animal = animals.choose(&mut rng).unwrap_or(&"monkey");

            let adjectives = vec![
                "curious",
                "crazy",
                "majestic",
                "ancient",
                "gentle",
                "brilliant",
                "calm",
                "humble",
                "tenacious",
                "loyal",
            ];
            let adjective = adjectives.choose(&mut rng).unwrap_or(&"curious");

            (
                "Page not Found",
                format!("The {adjective} {animal} is looking into what '{path}' is!"),
            )
        }
        Language::Portuguese => {
            // Using masculine nouns to simplify adjective agreement
            let animals = vec![
                "macaco",
                "ornitorrinco",
                "fénix",
                "coala",
                "cavalo",
                "gato",
                "cachorro",
                "panda",
                "axolote",
                "golfinho",
            ];
            let animal = animals.choose(&mut rng).unwrap_or(&"macaco");

            let adjectives = vec![
                "curioso",
                "louco",
                "majestoso",
                "ancião",
                "gentil",
                "brilhante",
                "calmo",
                "humilde",
                "tenaz",
                "leal",
            ];
            let adjective = adjectives.choose(&mut rng).unwrap_or(&"curioso");

            (
                "Página não encontrada",
                format!("O {animal} {adjective} está procurando o que é '{path}'!"),
            )
        }
    };

    html! {
        <div>
            <p><b>{title}</b></p>
            <br />
            <p>{message}</p>
        </div>
    }
}

pub fn get_page_not_found_window(path: String) -> WindowProps {
    WindowProps {
        title: AttrValue::from("error/404"),
        content: yew::html::ChildrenRenderer::new(vec![html! {
            <PageNotFoundLoader path={path.to_string()} />
        }]),
        x: 1.0,
        y: 10.0,
        width: 31.6,
        height: 27.3,
        buffer: 20.0,
        ..Default::default()
    }
}
